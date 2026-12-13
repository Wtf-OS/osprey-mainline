from pathlib import Path
p = Path('/home/debian/osprey-port/lineage/kernel/motorola/msm8916/drivers/usb/gadget/f_fs.c')
s = p.read_text()
def replace(old, new):
    global s
    assert s.count(old) == 1, old[:100]
    s = s.replace(old, new)
replace('\tstruct work_struct work;\n\n\tstruct ffs_data *ffs;', '\tstruct work_struct work;\n\tstruct completion done;\n\tint result;\n\n\tstruct ffs_data *ffs;')
s = s.replace('static int ffs_aio_cancel(struct kiocb *kiocb)', 'static int ffs_aio_cancel(struct kiocb *kiocb, struct io_event *event)')
replace('static void ffs_user_copy_worker(struct work_struct *work)', '''/* Keep private alive until completion and any in-flight cancel drop kiocb. */
static void ffs_aio_release(struct kiocb *kiocb)
{
	struct ffs_io_data *io_data = kiocb->private;

	if (io_data->read) {
		mmdrop(io_data->mm);
		kfree(io_data->iovec);
	}
	kfree(io_data->buf);
	kfree(io_data);
	kiocb->private = NULL;
}

static void ffs_user_copy_worker(struct work_struct *work)''')
replace('\tunsigned long flags;\n\n\tif (io_data->read && ret > 0)', '\tunsigned long flags;\n\tstruct kiocb *kiocb = io_data->kiocb;\n\n\tif (io_data->read && ret > io_data->len)\n\t\tret = -EOVERFLOW;\n\n\tif (io_data->read && ret > 0)')
replace('''	io_data->kiocb->ki_cancel = NULL;
	aio_complete(io_data->kiocb, ret, ret);

	spin_lock_irqsave(&io_data->ffs->eps_lock, flags);
	usb_ep_free_request(io_data->ep, io_data->req);
	io_data->req = NULL;
	spin_unlock_irqrestore(&io_data->ffs->eps_lock, flags);

	if (io_data->read) {
		mmdrop(io_data->mm);
		kfree(io_data->iovec);
	}
	kfree(io_data->buf);
	kfree(io_data);''', '''	spin_lock_irqsave(&io_data->ffs->eps_lock, flags);
	usb_ep_free_request(io_data->ep, io_data->req);
	io_data->req = NULL;
	spin_unlock_irqrestore(&io_data->ffs->eps_lock, flags);

	io_data->result = ret;
	if (is_sync_kiocb(kiocb)) {
		/* Stack kiocbs have no destructor and must not register a cancel. */
		ffs_aio_release(kiocb);
	} else {
		/* io_cancel must not return while the worker touches user memory. */
		complete(&io_data->done);
	}
	/* aio_complete owns ki_cancel; never overwrite KIOCB_CANCELLED. */
	aio_complete(kiocb, ret, 0);''')
replace('\tint buffer_len = 0;', '\tsize_t buffer_len = 0;')
replace('''			buffer_len = !io_data->read ? io_data->len : round_up(io_data->len,
						ep->ep->desc->wMaxPacketSize);''', '''			unsigned int maxpacket = le16_to_cpu(ep->ep->desc->wMaxPacketSize);

			if (!maxpacket || io_data->len > INT_MAX - maxpacket) {
				spin_unlock_irq(&epfile->ffs->eps_lock);
				ret = -EINVAL;
				goto error;
			}
			buffer_len = !io_data->read ? io_data->len :
				round_up(io_data->len, maxpacket);''')
replace('''				for (i = 0; i < io_data->nr_segs; i++) {
					if (unlikely(copy_from_user''', '''				for (i = 0; i < io_data->nr_segs; i++) {
					if (io_data->iovec[i].iov_len > io_data->len - pos) {
						ret = -EINVAL;
						goto error;
					}
					if (unlikely(copy_from_user''')
replace('''					pos += io_data->iovec[i].iov_len;
				}
			} else''', '''					pos += io_data->iovec[i].iov_len;
				}
				if (pos != io_data->len) {
					ret = -EINVAL;
					goto error;
				}
			} else''')
replace('req = usb_ep_alloc_request(ep->ep, GFP_KERNEL);', 'req = usb_ep_alloc_request(ep->ep, GFP_ATOMIC);')
replace('''			if (unlikely(ret)) {
				usb_ep_free_request(ep->ep, req);
				goto error_lock;
			}
			ret = -EIOCBQUEUED;
			kiocb_set_cancel_fn(io_data->kiocb, ffs_aio_cancel);''', '''			if (unlikely(ret)) {
				usb_ep_free_request(ep->ep, req);
				io_data->req = NULL;
				io_data->buf = NULL;
				goto error_lock;
			}
			ret = -EIOCBQUEUED;
			if (!is_sync_kiocb(io_data->kiocb))
				kiocb_set_cancel_fn(io_data->kiocb, ffs_aio_cancel);''')
replace('''	struct ffs_io_data *io_data = kiocb->private;
	struct ffs_epfile *epfile = kiocb->ki_filp->private_data;
	int value = -EINVAL;
	unsigned long flags;

	ENTER();

	spin_lock_irqsave(&epfile->ffs->eps_lock, flags);

	if (likely(io_data && io_data->ep && io_data->req))
		value = usb_ep_dequeue(io_data->ep, io_data->req);

	spin_unlock_irqrestore(&epfile->ffs->eps_lock, flags);

	return value;''', '''	struct ffs_io_data *io_data = kiocb->private;
	unsigned long flags;

	ENTER();

	/* The AIO core holds an extra ki_users reference for this callback. */
	spin_lock_irqsave(&io_data->ffs->eps_lock, flags);
	if (io_data->req)
		usb_ep_dequeue(io_data->ep, io_data->req);
	spin_unlock_irqrestore(&io_data->ffs->eps_lock, flags);

	/* Completion may already be copying data when cancellation wins. */
	wait_for_completion(&io_data->done);
	event->res = io_data->result;
	event->res2 = 0;
	aio_put_req(kiocb);
	return 0;''')
# Install the destructor only for heap-allocated asynchronous kiocbs.
s = s.replace('\tkiocb->private = io_data;\n\n\tret =', '\tinit_completion(&io_data->done);\n\tkiocb->private = io_data;\n\tif (!is_sync_kiocb(kiocb))\n\t\tkiocb->ki_dtor = ffs_aio_release;\n\n\tret =')
replace('''	kfree(io_data);
	return ret;
}

static ssize_t ffs_epfile_aio_read''', '''	kiocb->ki_dtor = NULL;
	ffs_aio_release(kiocb);
	return ret;
}

static ssize_t ffs_epfile_aio_read''')
replace('''	mmdrop(io_data->mm);
	kfree(iovec_copy);
	kfree(io_data);
	return ret;
}''', '''	kiocb->ki_dtor = NULL;
	ffs_aio_release(kiocb);
	return ret;
}''')
p.write_text(s)
print('Patched', p)
