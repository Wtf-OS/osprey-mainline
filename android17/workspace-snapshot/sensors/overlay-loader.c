// SPDX-License-Identifier: GPL-2.0-only
#include <linux/module.h>
#include <linux/of.h>
#include <linux/slab.h>
#include "overlay.h"
static int id;
static int __init apply(void)
{
    void *aligned = kmemdup(overlay, sizeof(overlay), GFP_KERNEL);
    int ret;
    if (!aligned)
        return -ENOMEM;
    ret = of_overlay_fdt_apply(aligned, sizeof(overlay), &id, NULL);
    kfree(aligned);
    return ret;
}
static void __exit remove_overlay(void) { of_overlay_remove(&id); }
module_init(apply);
module_exit(remove_overlay);
MODULE_LICENSE("GPL");
