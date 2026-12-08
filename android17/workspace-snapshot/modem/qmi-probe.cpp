#include "qmi-backend.h"
#include "qmi-uim.h"
#include <cstdio>
#include <cassert>
int main() {
    const std::vector<uint8_t> fixture={1,1,0,5,2,4,0,0,0,0,0};
    const auto parsed=QmiReply::parse(fixture);
    assert(parsed.valid && !parsed.error && parsed.field(1)==std::vector<uint8_t>{5});
    for (size_t size=0;size<fixture.size();++size) {
        assert(!QmiReply::parse({fixture.begin(),fixture.begin()+size}).valid);
    }
    assert(!QmiReply::parse({2,255,255,0}).valid);
    assert(!QmiReply::parse({2,4,0,1,0,0,0}).valid);
    assert(!QmiReply::parse({2,4,0,0,0,0,0,2,4,0,0,0,0,0}).valid);
    const auto failure=QmiReply::parse({2,4,0,1,0,3,0});
    assert(failure.valid && failure.error==3);
    const std::vector<uint8_t> absent={255,255,255,255,255,255,255,255,1,0,0,0,0,0,0};
    assert(UimCardStatus::parse(absent).valid && UimCardStatus::parse(absent).state==0);
    for (size_t size=0;size<absent.size();++size)
        assert(!UimCardStatus::parse({absent.begin(),absent.begin()+size}).valid);
    auto malformed=absent;
    malformed[14]=1;
    assert(!UimCardStatus::parse(malformed).valid);
    QmiBackend modem;
    if (!modem.openPort()) { std::fprintf(stderr,"NAS client allocation failed\n"); return 1; }
    for (uint16_t message : {0x24,0x4f,0x20,0x2f}) {
        const auto reply=message==0x2f ? modem.uim(message) : modem.nas(message);
        std::printf("%s 0x%04x valid=%d error=%u\n",message==0x2f ? "UIM" : "NAS",message,reply.valid,reply.error);
        if (message==0x2f && reply.valid && !reply.error) {
            const auto card=UimCardStatus::parse(reply.field(0x10));
            std::printf("card decoded=%d state=%d pin=%d\n",card.valid,card.state,card.pin);
        }
        for (size_t off=0; off<reply.tlvs.size();) {
            const auto length=QmiReply::u16(reply.tlvs.data()+off+1);
            std::printf(" TLV 0x%02x:",reply.tlvs[off]);
            for (size_t n=0;n<length;++n) std::printf(" %02x",reply.tlvs[off+3+n]);
            std::putchar('\n');
            off+=3+length;
        }
    }
    modem.closePort();
    const auto reopened=modem.uim(0x2f);
    std::printf("UIM reopen valid=%d error=%u bytes=%zu\n",reopened.valid,reopened.error,reopened.tlvs.size());
    if (!reopened.valid || reopened.error || !UimCardStatus::parse(reopened.field(0x10)).valid) return 1;
    std::puts("UIM reopen succeeded");
}
