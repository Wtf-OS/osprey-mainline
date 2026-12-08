#include <hardware/gralloc.h>
#include <dlfcn.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>
#include <cassert>
#include <cstdio>
#include <cstring>
#include <chrono>
#include <vector>
#include <algorithm>
int main(int argc,char **argv){
 assert(argc==2);auto copy=(void*(*)(void*,const void*,size_t))dlsym(RTLD_DEFAULT,"memcpy");assert(copy);
 void *library=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);if(!library)fprintf(stderr,"%s\n",dlerror());assert(library);
 auto *module=static_cast<gralloc_module_t*>(dlsym(library,HAL_MODULE_INFO_SYM_AS_STR));assert(module);
 alloc_device_t *device=nullptr;assert(gralloc_open(&module->common,&device)==0);
 constexpr size_t payload=4*1024*1024,capacity=24*1024*1024;
 std::vector<unsigned char> expected(payload),changed(payload),actual(payload);
 for(size_t i=0;i<payload;++i){expected[i]=(i*37+(i>>10))&255;changed[i]=expected[i]^0x5a;}
 for(bool camera : {false,true}){
  int usage=GRALLOC_USAGE_SW_READ_OFTEN|GRALLOC_USAGE_SW_WRITE_OFTEN|(camera?GRALLOC_USAGE_HW_CAMERA_WRITE:0);
  buffer_handle_t handle=nullptr;int stride=0;
  assert(device->alloc(device,capacity,1,HAL_PIXEL_FORMAT_BLOB,usage,&handle,&stride)==0);
  void *address=nullptr;assert(module->lock(module,handle,GRALLOC_USAGE_SW_WRITE_OFTEN,0,0,capacity,1,&address)==0);assert(address);
  memcpy(address,expected.data(),payload);assert(module->unlock(module,handle)==0);
  assert(module->lock(module,handle,GRALLOC_USAGE_SW_READ_OFTEN,0,0,capacity,1,&address)==0);
  std::vector<long long> times;
  for(unsigned n=0;n<12;++n){auto start=std::chrono::steady_clock::now();copy(actual.data(),address,payload);auto stop=std::chrono::steady_clock::now();assert(actual==expected);times.push_back(std::chrono::duration_cast<std::chrono::microseconds>(stop-start).count());}
  printf("cold_first_copy_us=%lld\n",times.front());assert(module->unlock(module,handle)==0);std::sort(times.begin(),times.end());
  printf("blob camera=%d usage=0x%x stride=%d read_4mb_median_us=%lld parity=exact\n",int(camera),usage,stride,times[times.size()/2]);fflush(stdout);
  int ready[2],go[2];assert(pipe(ready)==0&&pipe(go)==0);pid_t child=fork();assert(child>=0);
  if(!child){close(ready[0]);close(go[1]);void *map=mmap(nullptr,payload,PROT_READ,MAP_SHARED,handle->data[0],0);assert(map!=MAP_FAILED);auto coldStart=std::chrono::steady_clock::now();assert(!memcmp(map,expected.data(),payload));printf("exported_cold_read_us=%lld\n",(long long)std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-coldStart).count());fflush(stdout);char signal=1;assert(write(ready[1],&signal,1)==1);assert(read(go[0],&signal,1)==1);assert(!memcmp(map,changed.data(),payload));assert(munmap(map,payload)==0);_exit(0);}
  close(ready[1]);close(go[0]);char signal;assert(read(ready[0],&signal,1)==1);
  assert(module->lock(module,handle,GRALLOC_USAGE_SW_WRITE_OFTEN,0,0,capacity,1,&address)==0);memcpy(address,changed.data(),payload);assert(module->unlock(module,handle)==0);
  assert(write(go[1],&signal,1)==1);int status;assert(waitpid(child,&status,0)==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0);close(ready[0]);close(go[1]);
  assert(device->free(device,handle)==0);puts("Cross-process cached mapping sees subsequent CPU writes: passed");
 }

 FILE *maps=fopen("/proc/self/maps","r");assert(maps);char line[2048];while(fgets(line,sizeof(line),maps))if(strstr(line,"libminigbm_gralloc"))fputs(line,stdout);fclose(maps);
 assert(gralloc_close(device)==0);dlclose(library);
}
