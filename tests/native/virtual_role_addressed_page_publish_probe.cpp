#define OPENPOKER_ROLE_COLD_APPEND_LOG
#define OPENPOKER_ROLE_COLD_COMPACT_APPEND
#define OPENPOKER_ROLE_COLD_SHARED_READS
#define OPENPOKER_ROLE_COLD_DURABLE_BATCH
#define OPENPOKER_ROLE_COLD_DURABLE_TRAINING
#include "../../native/virtual_role_addressed_page_publish.hpp"
#include <iostream>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif

namespace p=openpoker::virtual_role_authenticated_pages;
namespace a=openpoker::virtual_role_addressed_page_log;
namespace pub=openpoker::virtual_role_addressed_page_publish;
namespace cow=openpoker::virtual_role_authenticated_page_cow;
namespace {
inline constexpr std::size_t header=216,request_cap=header+a::frame_bytes+
    static_cast<std::size_t>(pub::page_delta_cap+pub::row_delta_cap);
struct Request {
    p::Word action=0,epoch=0;unsigned failpoint=0;
    a::Identity identity{};p::Hash trust{},next{};
    p::Bytes frame{},pages{},rows{};
};
Request parse(p::Bytes raw) {
    p::require(raw.size()>=header && p::magic(raw,"OPLMPU01") && p::word(raw,8)==1,
        "addressed publisher named request magic/version");
    Request r{};r.action=p::word(raw,16);r.epoch=p::word(raw,24);
    const auto point=p::word(raw,32),pages=p::word(raw,40),rows=p::word(raw,48);
    p::require(r.action<=2 && r.epoch>=32 && r.epoch<=48 && point<=8 &&
        pages<=pub::page_delta_cap && rows<=pub::row_delta_cap,
        "addressed publisher bounded exact request mode/extent");
    r.failpoint=static_cast<unsigned>(point);
    std::copy_n(raw.begin()+56,r.identity.size(),r.identity.begin());r.trust=p::read_hash(raw,152);
    r.next=p::read_hash(raw,184);
    if(r.action==0) {
        p::require(raw.size()==header+a::frame_bytes+pages+rows && r.next!=p::zero_hash && r.epoch<48,
            "addressed publisher exact publication request extent");
        r.frame=raw.subspan(header,a::frame_bytes);
        r.pages=raw.subspan(header+a::frame_bytes,static_cast<std::size_t>(pages));
        r.rows=raw.subspan(header+a::frame_bytes+static_cast<std::size_t>(pages),static_cast<std::size_t>(rows));
    } else {
        p::require(raw.size()==header && !point && !pages && !rows && r.next==p::zero_hash,
            "addressed publisher exact recovery/lock request");
    }
    return r;
}
void proof(const pub::Publisher& owner,p::Word action) {
    constexpr std::size_t bytes=8+16+a::frame_bytes+32+16*8+8;
    std::array<unsigned char,bytes> raw{};
    cow::set_magic(raw,0,"OPLMPA01");cow::set_word(raw,8,1);cow::set_word(raw,16,action);
    const auto frame=a::frame_wire(owner.current());
    cow::set_bytes(raw,24,frame);cow::set_bytes(raw,24+a::frame_bytes,p::hash(frame,a::frame_domain));
    const auto receipt=owner.receipt().values();
    std::size_t at=24+a::frame_bytes+32;
    for(auto w:receipt){cow::set_word(raw,at,w);at+=8;}
    cow::set_word(raw,at,bytes);
#ifdef _WIN32
    p::require(_setmode(_fileno(stdout),_O_BINARY)!=-1,"addressed publisher binary evidence mode");
#endif
    std::cout.write(reinterpret_cast<const char*>(raw.data()),static_cast<std::streamsize>(raw.size()));
    p::require(bool(std::cout),"addressed publisher exact proof output");
}
}
int main(int argc,char** argv) try {
    p::require(argc==3,"addressed publisher explicit request and isolated fixture directory");
    std::array<unsigned char,request_cap> raw{};
    const auto n=p::read_file(std::filesystem::path(argv[1]),raw,header);
    const auto request=parse(std::span(raw).first(n));
    pub::Publisher owner(std::filesystem::path(argv[2]),request.identity,request.trust,request.epoch);
    if(request.action==0) {
        owner.publish(request.frame,request.next,request.pages,request.rows,request.failpoint);
    } else if(request.action==1) {
        owner.recover();
    } else {
        std::cout<<"OPL_LOCK_READY\n"<<std::flush;
        p::require(std::cin.get()=='R',"addressed publisher lock holder release byte");
        std::cout<<"OPL_LOCK_RELEASED\n"<<std::flush;return 0;
    }
    proof(owner,request.action);return 0;
} catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 2;}
