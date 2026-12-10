#define OPENPOKER_ROLE_COLD_APPEND_LOG
#define OPENPOKER_ROLE_COLD_COMPACT_APPEND
#define OPENPOKER_ROLE_COLD_SHARED_READS
#define OPENPOKER_ROLE_COLD_DURABLE_BATCH
#include "../../native/virtual_role_addressed_page_log.hpp"
#include <iostream>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif

namespace p=openpoker::virtual_role_authenticated_pages;
namespace cow=openpoker::virtual_role_authenticated_page_cow;
namespace a=openpoker::virtual_role_addressed_page_log;
namespace {
inline constexpr std::size_t request_cap=256*1024,output_cap=524288,max_epochs=16;
struct Epoch {
    p::Word epoch=0;
    std::size_t changes=0,queries=0,query_offset=0,entry_offset=0,segment_offset=0,segment_size=0;
};
struct Query {
    a::Identity identity{};
    p::Hash trust{};
    std::array<Epoch,max_epochs> epochs{};
    std::size_t count=0,total_changes=0,total_queries=0;
};
Query parse(p::Bytes raw) {
    p::require(raw.size()>=176 && p::magic(raw,"OPLMAP02") && p::word(raw,8)==1 && p::word(raw,16)==32,
        "addressed page named combined request magic/version and prior epoch");
    const auto count=p::word(raw,24),changes=p::word(raw,32),queries=p::word(raw,40);
    p::require(count>0 && count<=max_epochs && changes>0 && changes<=p::query_cap && queries<=p::query_cap,
        "addressed page bounded combined request inventory");
    Query result{};result.count=static_cast<std::size_t>(count);
    result.total_changes=static_cast<std::size_t>(changes);result.total_queries=static_cast<std::size_t>(queries);
    std::copy_n(raw.begin()+48,result.identity.size(),result.identity.begin());result.trust=p::read_hash(raw,144);
    std::size_t at=176,used_changes=0,used_queries=0;
    for(std::size_t i=0;i<result.count;++i) {
        p::require(at<=raw.size() && 32<=raw.size()-at,"addressed page complete epoch request header");
        auto& e=result.epochs[i];e.epoch=p::word(raw,at);
        const auto n=p::word(raw,at+8),q=p::word(raw,at+16),size=p::word(raw,at+24);at+=32;
        p::require(e.epoch==33+i && n>0 && n<=cow::changes_cap && n<=changes-used_changes &&
            q<=cow::changes_cap && q<=queries-used_queries && size<=289*n && q<=(raw.size()-at)/8,
            "addressed page exact bounded consecutive epoch inventory");
        e.changes=static_cast<std::size_t>(n);e.queries=static_cast<std::size_t>(q);e.query_offset=at;
        for(std::size_t j=0;j<e.queries;++j) {
            const auto key=p::word(raw,at);at+=8;p::valid_key(key);
            for(std::size_t k=0;k<j;++k)p::require(key!=p::word(raw,e.query_offset+8*k),
                "addressed page duplicate within-generation query");
        }
        p::require(n<=(raw.size()-at)/p::leaf_bytes,"addressed page complete sorted upsert records");
        e.entry_offset=at;p::Word previous=0;
        for(std::size_t j=0;j<e.changes;++j) {
            const auto entry=p::read_entry(raw,at);at+=p::leaf_bytes;
            p::require(j==0 || previous<entry.packed,"addressed page sorted unique epoch updates");
            previous=entry.packed;
        }
        p::require(size<=raw.size()-at,"addressed page complete bounded row delta");
        e.segment_offset=at;e.segment_size=static_cast<std::size_t>(size);at+=e.segment_size;
        used_changes+=e.changes;used_queries+=e.queries;
    }
    p::require(at==raw.size() && used_changes==result.total_changes && used_queries==result.total_queries,
        "addressed page exact complete combined request extent");
    return result;
}
class Output {
    std::vector<unsigned char> raw_;
public:
    Output(){raw_.reserve(output_cap);}
    void bytes(p::Bytes data) {
        p::require(data.size()<=output_cap-raw_.size(),"addressed page bounded exact evidence");
        raw_.insert(raw_.end(),data.begin(),data.end());
    }
    void word(p::Word value) {
        std::array<unsigned char,8> raw{};cow::set_word(raw,0,value);bytes(raw);
    }
    void magic(std::string_view value) {
        for(char c:value){const std::array<unsigned char,1> raw{static_cast<unsigned char>(c)};bytes(raw);}
    }
    void finish() {
        word(raw_.size()+8);
#ifdef _WIN32
        p::require(_setmode(_fileno(stdout),_O_BINARY)!=-1,"addressed page binary evidence mode");
#endif
        std::cout.write(reinterpret_cast<const char*>(raw_.data()),static_cast<std::streamsize>(raw_.size()));
        p::require(bool(std::cout),"addressed page exact combined evidence output");
    }
};
}
int main(int argc,char** argv) try {
    p::require(argc==4,"addressed page explicit request, immutable prefix and isolated staging paths");
    std::array<unsigned char,request_cap> raw{};
    const auto n=p::read_file(std::filesystem::path(argv[1]),raw,176);
    const auto bytes=std::span(raw).first(n);const auto q=parse(bytes);
    a::Owner owner(std::filesystem::absolute(std::filesystem::path(argv[2])).lexically_normal(),
        std::filesystem::absolute(std::filesystem::path(argv[3])).lexically_normal(),q.identity,q.trust);
    Output out;out.magic("OPLMAE02");out.word(1);out.word(q.count);out.word(q.total_changes);out.word(q.total_queries);
    out.bytes(q.identity);out.bytes(q.trust);
    for(std::size_t i=0;i<q.count;++i) {
        const auto& e=q.epochs[i];out.word(e.epoch);out.word(e.queries);
        for(std::size_t j=0;j<e.queries;++j) {
            const auto key=p::word(bytes,e.query_offset+8*j);
            const auto result=owner.lookup(key);
            out.word(key);out.word(result.entry?result.entry->present?2:1:0);out.word(result.size);
            if(result.entry)out.bytes(result.entry->wire);
            out.bytes(std::span(result.record).first(result.size));
        }
        std::array<p::Entry,cow::changes_cap> entries{};
        for(std::size_t j=0;j<e.changes;++j)entries[j]=p::read_entry(bytes,e.entry_offset+j*p::leaf_bytes);
        owner.advance(e.epoch,std::span(entries).first(e.changes),bytes.subspan(e.segment_offset,e.segment_size));
        const auto frame=a::frame_wire(owner.generation());out.bytes(frame);out.bytes(p::hash(frame,a::frame_domain));
        for(auto word:owner.receipt().values())out.word(word);
    }
    out.finish();return 0;
} catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 2;}
