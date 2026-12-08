"""Exercise the actual encoder streamoff wrapper with runtime PM stubs."""
from pathlib import Path
import subprocess

perf = Path(__file__).resolve().parent
source = Path('/home/debian/osprey-port/linux-mainline-osprey/drivers/media/platform/qcom/venus/venc.c').read_text()
start = source.index('static void venc_stop_streaming(')
body = source[start:source.index('\n}\n', start)+3]
start = source.index('static int\nvenc_encoder_cmd(')
command = source[start:source.index('\n}\n', start)+3]
assert '.stop_streaming = venc_stop_streaming,' in source
code = r'''
#include <assert.h>
#include <stdbool.h>
enum {VB2_BUF_STATE_ERROR=5, V4L2_ENC_CMD_STOP=0, V4L2_ENC_CMD_START=1,
 VENUS_ENC_STATE_ENCODING=2,VENUS_ENC_STATE_DRAIN=3,VENUS_ENC_STATE_STOPPED=4,
 HFI_BUFFER_INPUT=1,HFI_BUFFERFLAG_EOS=2,EBUSY=16};
struct m2m {struct {int q;} cap_q_ctx;};
struct venus_inst {int lock;bool session_error;int enc_state,streamon_out,streamon_cap;
 struct {struct m2m *m2m_ctx;} fh;};
struct vb2_queue {unsigned type;struct venus_inst *priv;};
struct file {struct venus_inst *priv;};
struct v4l2_encoder_cmd {int cmd;};
struct hfi_frame_data {int buffer_type,flags;unsigned device_addr;};
static int resume_error, refs, hardware_stops, queue_errors, returned_type, touched, puts;
static int try_error,hfi_error,drains,cleared;
static bool powered;
static void *vb2_get_drv_priv(struct vb2_queue *q){return q->priv;}
static int venc_pm_get(struct venus_inst *i){(void)i;if(resume_error)return resume_error;refs++;powered=true;return 0;}
static void mutex_lock(int *lock){assert(!*lock);*lock=1;}
static void mutex_unlock(int *lock){assert(*lock);*lock=0;}
static void venus_helper_vb2_queue_error(struct venus_inst *i){assert(i->lock);queue_errors++;}
static void venus_helper_buffers_done(struct venus_inst *i,unsigned type,int state){assert(i->lock&&state==VB2_BUF_STATE_ERROR);returned_type=type;}
static void venus_helper_vb2_stop_streaming(struct vb2_queue *q){assert(powered&&refs==1&&!q->priv->lock);hardware_stops++;}
static void venc_pm_touch(struct venus_inst *i){(void)i;assert(refs==1);touched++;}
static int venc_pm_put(struct venus_inst *i,bool autosuspend){(void)i;assert(refs==1&&autosuspend);refs--;powered=false;puts++;return 0;}
static struct venus_inst *to_inst(struct file *f){return f->priv;}
static int v4l2_m2m_ioctl_try_encoder_cmd(struct file *f,void *fh,struct v4l2_encoder_cmd *c){(void)f;(void)fh;(void)c;return try_error;}
static int hfi_session_process_buf(struct venus_inst *i,struct hfi_frame_data *d){assert(i->lock&&powered&&refs==1&&d->buffer_type==HFI_BUFFER_INPUT&&(d->flags&HFI_BUFFERFLAG_EOS));drains++;return hfi_error;}
static void vb2_clear_last_buffer_dequeued(void *q){(void)q;cleared++;}
''' + body + command + r'''
int main(void){
 struct venus_inst inst={0};struct vb2_queue q={9,&inst};
 for(int initial=0;initial<2;initial++){
  powered=initial;int stops=hardware_stops;
  venc_stop_streaming(&q);
  assert(hardware_stops==stops+1&&refs==0&&!inst.lock&&!powered);
 }
 assert(touched==2&&puts==2);
 resume_error=-5;venc_stop_streaming(&q);
 assert(inst.session_error&&queue_errors==1&&returned_type==9&&!inst.lock);
 assert(refs==0&&hardware_stops==2&&puts==2&&touched==2);
 struct file f={&inst};struct v4l2_encoder_cmd cmd={V4L2_ENC_CMD_STOP};
 resume_error=0;inst.enc_state=VENUS_ENC_STATE_ENCODING;inst.streamon_out=inst.streamon_cap=1;
 assert(venc_encoder_cmd(&f,0,&cmd)==0&&drains==1&&inst.enc_state==VENUS_ENC_STATE_DRAIN&&refs==0);
 inst.enc_state=VENUS_ENC_STATE_ENCODING;hfi_error=-5;
 assert(venc_encoder_cmd(&f,0,&cmd)==-5&&drains==2&&inst.enc_state==VENUS_ENC_STATE_ENCODING&&refs==0);
 int old_puts=puts;resume_error=-5;
 assert(venc_encoder_cmd(&f,0,&cmd)==-5&&drains==2&&puts==old_puts&&refs==0&&!inst.lock);
 resume_error=0;try_error=-22;
 assert(venc_encoder_cmd(&f,0,&cmd)==-22&&puts==old_puts&&refs==0);
 try_error=0;inst.streamon_cap=0;
 assert(venc_encoder_cmd(&f,0,&cmd)==0&&drains==2&&refs==0&&!inst.lock);
 cmd.cmd=V4L2_ENC_CMD_START;inst.enc_state=VENUS_ENC_STATE_DRAIN;
 assert(venc_encoder_cmd(&f,0,&cmd)==-EBUSY&&refs==0&&!inst.lock);
 struct m2m ctx={0};inst.fh.m2m_ctx=&ctx;inst.enc_state=VENUS_ENC_STATE_STOPPED;
 assert(venc_encoder_cmd(&f,0,&cmd)==0&&cleared==1&&inst.enc_state==VENUS_ENC_STATE_ENCODING&&refs==0);
 return 0;
}
'''
path = perf/'VenusStreamoffPmCheck.c'
path.write_text(code)
subprocess.run(['gcc', '-std=c11', '-Wall', '-Wextra', '-Werror', str(path), '-o', '/tmp/venus-streamoff-pm-check'], check=True)
subprocess.run(['/tmp/venus-streamoff-pm-check'], check=True)
print('Production streamoff/EOS: idle/active device, balanced PM, resume/validation/HFI failures, partial queues and restart states passed')
