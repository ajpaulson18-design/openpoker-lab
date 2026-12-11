#define OPENPOKER_ROLE_COLD_APPEND_LOG
#define OPENPOKER_ROLE_COLD_COMPACT_APPEND
#define OPENPOKER_ROLE_COLD_SHARED_READS
#define OPENPOKER_ROLE_COLD_DURABLE_BATCH
#include "../../native/virtual_role_authenticated_page_cow.hpp"
#include <iostream>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif

namespace p=openpoker::virtual_role_authenticated_pages;
namespace cow=openpoker::virtual_role_authenticated_page_cow;
namespace {
inline constexpr std::size_t request_cap=256*1024,max_generations=16;
inline constexpr std::size_t output_cap=32*1024;
struct Epoch {
    p::Word epoch=0;std::size_t count=0,entry_offset=0,segment_offset=0,segment_size=0;
};
struct Query {
    p::Hash trust{};
    std::array<Epoch,max_generations> epochs{};
    std::size_t count=0,total=0;
};
Query parse(p::Bytes raw) {
    p::require(raw.size()>=72 && p::magic(raw,"OPLMPC01") && p::word(raw,8)==1 &&
        p::word(raw,16)==32,"page COW named request magic/version and prior epoch");
    const auto groups=p::word(raw,24),total=p::word(raw,32);
    p::require(groups>0 && groups<=max_generations && total>0 && total<=p::query_cap,
        "page COW bounded request inventory");
    Query q{};q.count=static_cast<std::size_t>(groups);q.total=static_cast<std::size_t>(total);
    q.trust=p::read_hash(raw,40);
    std::size_t at=72,used=0;
    for(std::size_t i=0;i<q.count;++i) {
        p::require(at<=raw.size() && 24<=raw.size()-at,"page COW complete epoch header");
        auto& e=q.epochs[i];e.epoch=p::word(raw,at);
        const auto count=p::word(raw,at+8),segment_size=p::word(raw,at+16);at+=24;
        p::require(e.epoch==33+i && count>0 && count<=cow::changes_cap && count<=total-used &&
            segment_size<=289*count && count<=(raw.size()-at)/p::leaf_bytes,
            "page COW consecutive epoch and bounded entries");
        e.count=static_cast<std::size_t>(count);e.entry_offset=at;
        p::Word previous=0;
        for(std::size_t j=0;j<e.count;++j) {
            const auto entry=p::read_entry(raw,at);at+=p::leaf_bytes;
            p::require(j==0 || previous<entry.packed,"page COW sorted unique epoch upserts");
            previous=entry.packed;
        }
        p::require(segment_size<=raw.size()-at,"page COW bounded complete epoch segment");
        e.segment_offset=at;e.segment_size=static_cast<std::size_t>(segment_size);at+=e.segment_size;
        used+=e.count;
    }
    p::require(at==raw.size() && used==q.total,"page COW exact complete request extent");
    return q;
}
class Output {
    std::array<unsigned char,output_cap> raw_{};
    std::size_t used_=0;
public:
    void bytes(p::Bytes raw) {
        p::require(raw.size()<=raw_.size()-used_,"page COW bounded exact evidence");
        cow::set_bytes(raw_,used_,raw);used_+=raw.size();
    }
    void word(p::Word value) {
        std::array<unsigned char,8> raw{};cow::set_word(raw,0,value);bytes(raw);
    }
    void magic(std::string_view value) {
        cow::set_magic(raw_,used_,value);used_+=value.size();
    }
    void finish() {
        word(used_+8);
#ifdef _WIN32
        p::require(_setmode(_fileno(stdout),_O_BINARY)!=-1,"page COW binary evidence mode");
#endif
        std::cout.write(reinterpret_cast<const char*>(raw_.data()),static_cast<std::streamsize>(used_));
        p::require(bool(std::cout),"page COW exact evidence output");
    }
};
}
int main(int argc,char** argv) try {
    p::require(argc==4,"page COW explicit request, immutable prior and isolated staging paths");
    std::array<unsigned char,request_cap> raw{};
    const auto size=p::read_file(std::filesystem::path(argv[1]),raw,72);
    const auto bytes=std::span(raw).first(size);
    const auto q=parse(bytes);
    cow::Builder owner(std::filesystem::absolute(std::filesystem::path(argv[2])).lexically_normal(),
        std::filesystem::absolute(std::filesystem::path(argv[3])).lexically_normal(),q.trust);
    Output out;out.magic("OPLMCE01");out.word(1);out.word(q.count);out.word(q.total);out.bytes(q.trust);
    for(std::size_t i=0;i<q.count;++i) {
        const auto& epoch=q.epochs[i];
        std::array<p::Entry,cow::changes_cap> entries{};
        for(std::size_t j=0;j<epoch.count;++j)
            entries[j]=p::read_entry(bytes,epoch.entry_offset+j*p::leaf_bytes);
        owner.advance(epoch.epoch,std::span(entries).first(epoch.count),
            bytes.subspan(epoch.segment_offset,epoch.segment_size));
        const auto frame=cow::generation_wire(owner.generation());
        out.bytes(frame);out.bytes(p::hash(frame,p::generation_domain));
        for(auto word:owner.receipt().values())out.word(word);
    }
    out.finish();return 0;
} catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 2;}
