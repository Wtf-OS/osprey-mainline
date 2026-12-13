import re

# 1. if_addr.h
path1 = "/home/debian/osprey-port/lineage/kernel/motorola/msm8916/include/uapi/linux/if_addr.h"
with open(path1, "r") as f:
    c = f.read()
if "IFA_FLAGS," not in c:
    c = c.replace("IFA_MULTICAST,", "IFA_MULTICAST,\n\tIFA_FLAGS,")
    with open(path1, "w") as f:
        f.write(c)
    print("Updated if_addr.h")
else:
    print("if_addr.h already has IFA_FLAGS")

# 2. devinet.c
path2 = "/home/debian/osprey-port/lineage/kernel/motorola/msm8916/net/ipv4/devinet.c"
with open(path2, "r") as f:
    c = f.read()
if "[IFA_FLAGS]" not in c:
    c = c.replace("[IFA_CACHEINFO]\t\t= { .len = sizeof(struct ifa_cacheinfo) },",
                  "[IFA_CACHEINFO]\t\t= { .len = sizeof(struct ifa_cacheinfo) },\n\t[IFA_FLAGS]\t\t= { .type = NLA_U32 },")
    c = c.replace("+ nla_total_size(sizeof(struct ifa_cacheinfo)); /* IFA_CACHEINFO */",
                  "+ nla_total_size(4) /* IFA_FLAGS */\n\t       + nla_total_size(sizeof(struct ifa_cacheinfo)); /* IFA_CACHEINFO */")
    c = c.replace("put_cacheinfo(skb, ifa->ifa_cstamp, ifa->ifa_tstamp,",
                  "nla_put_u32(skb, IFA_FLAGS, ifa->ifa_flags) ||\n\t    put_cacheinfo(skb, ifa->ifa_cstamp, ifa->ifa_tstamp,")
    with open(path2, "w") as f:
        f.write(c)
    print("Updated devinet.c")
else:
    print("devinet.c already updated")

# 3. addrconf.c
path3 = "/home/debian/osprey-port/lineage/kernel/motorola/msm8916/net/ipv6/addrconf.c"
with open(path3, "r") as f:
    c = f.read()
if "[IFA_FLAGS]" not in c:
    c = c.replace("[IFA_CACHEINFO]\t\t= { .len = sizeof(struct ifa_cacheinfo) },",
                  "[IFA_CACHEINFO]\t\t= { .len = sizeof(struct ifa_cacheinfo) },\n\t[IFA_FLAGS]\t\t= { .type = NLA_U32 },")
    c = c.replace("+ nla_total_size(sizeof(struct ifa_cacheinfo));",
                  "+ nla_total_size(sizeof(struct ifa_cacheinfo))\n\t       + nla_total_size(4) /* IFA_FLAGS */;")
    c = c.replace("put_cacheinfo(skb, ifa->cstamp, ifa->tstamp, preferred, valid) < 0) {",
                  "put_cacheinfo(skb, ifa->cstamp, ifa->tstamp, preferred, valid) < 0 ||\n\t    nla_put_u32(skb, IFA_FLAGS, ifa->flags) < 0) {")
    with open(path3, "w") as f:
        f.write(c)
    print("Updated addrconf.c")
else:
    print("addrconf.c already updated")

# 4. csrUtil.c
path4 = "/home/debian/osprey-port/lineage/kernel/motorola/msm8916/drivers/staging/prima/CORE/SME/src/csr/csrUtil.c"
with open(path4, "r") as f:
    c = f.read()
target = """       else if (!(*pFilterMFPEnabled) && *pFilterMFPCapable &&
                (apProfileMFPCapable == 1))
       {
           VOS_TRACE(VOS_MODULE_ID_SME, VOS_TRACE_LEVEL_INFO,
           "we don't need PMF connection eventhough both parties are capable");
           return VOS_FALSE;
       }"""
replacement = """       else if (!(*pFilterMFPEnabled) && *pFilterMFPCapable &&
                (apProfileMFPCapable == 1))
       {
           VOS_TRACE(VOS_MODULE_ID_SME, VOS_TRACE_LEVEL_INFO,
           "we don't need PMF connection eventhough both parties are capable (allowing non-PMF connection)");
           return VOS_TRUE;
       }"""
if target in c:
    c = c.replace(target, replacement)
    with open(path4, "w") as f:
        f.write(c)
    print("Updated csrUtil.c")
else:
    print("csrUtil.c target not matched or already replaced")
