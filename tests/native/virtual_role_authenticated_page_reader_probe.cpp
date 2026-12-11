#define OPENPOKER_ROLE_COLD_APPEND_LOG
#define OPENPOKER_ROLE_COLD_COMPACT_APPEND
#define OPENPOKER_ROLE_COLD_SHARED_READS
#define OPENPOKER_ROLE_COLD_DURABLE_BATCH
#include "../../native/virtual_role_authenticated_pages.hpp"
#include <iostream>
#include <vector>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif

namespace p=openpoker::virtual_role_authenticated_pages;
namespace {
inline constexpr std::size_t request_cap=8192,output_cap=524288,max_generations=17;
struct Group {p::Word epoch=0; p::Hash trust{};std::size_t begin=0,count=0;};
struct Query {
    bool filter=false;
    std::array<Group,max_generations> groups{};
    std::array<p::Word,p::query_cap> keys{};
    std::size_t count=0,total=0;
};
Query parse_request(const std::filesystem::path& path) {
    std::array<unsigned char,request_cap> bytes{};
    const auto n=p::read_file(path,bytes,40);
    p::Bytes raw=std::span(bytes).first(n);
    p::require(p::magic(raw,"OPLMPQ01") && p::word(raw,8)==1,"page reader named request magic/version");
    const auto filter=p::word(raw,16),count=p::word(raw,24),total=p::word(raw,32);
    p::require(filter<=1 && count>0 && count<=max_generations && total<=p::query_cap,
        "page reader bounded request inventory");
    Query query{};query.filter=filter!=0;query.count=static_cast<std::size_t>(count);query.total=static_cast<std::size_t>(total);
    std::size_t at=40,used=0;
    p::Word previous=0;
    for(std::size_t i=0;i<query.count;++i) {
        p::require(at<=n && 48<=n-at,"page reader complete generation query header");
        auto& g=query.groups[i];g.epoch=p::word(raw,at);g.trust=p::read_hash(raw,at+8);
        const auto rows=p::word(raw,at+40);at+=48;
        p::require(g.epoch>=32 && g.epoch<=48 && g.epoch>previous && rows<=query.total-used,
            "page reader exact increasing query generations and row bound");
        p::require(at<=n && rows<=(n-at)/8,"page reader complete query keys");
        g.begin=used;g.count=static_cast<std::size_t>(rows);
        for(std::size_t j=0;j<g.count;++j) {
            const auto key=p::word(raw,at);at+=8;p::valid_key(key);
            for(std::size_t k=g.begin;k<used;++k)p::require(query.keys[k]!=key,"page reader duplicate within-generation query");
            query.keys[used++]=key;
        }
        previous=g.epoch;
    }
    p::require(at==n && used==query.total,"page reader exact complete request extent");
    return query;
}
class Output final {
    std::vector<unsigned char> raw_;
public:
    Output(){raw_.reserve(output_cap);}
    void bytes(p::Bytes data) {
        p::require(data.size()<=output_cap-raw_.size(),"page reader bounded evidence output");
        raw_.insert(raw_.end(),data.begin(),data.end());
    }
    void magic(std::string_view m) {
        for(char c:m){const std::array<unsigned char,1> b{static_cast<unsigned char>(c)};bytes(b);}
    }
    void word(p::Word value) {
        std::array<unsigned char,8> raw{};
        for(std::size_t i=0;i<8;++i)raw[i]=static_cast<unsigned char>(value>>(8*i));
        bytes(raw);
    }
    void finish() {
        word(raw_.size()+8);
#ifdef _WIN32
        p::require(_setmode(_fileno(stdout),_O_BINARY)!=-1,"page reader binary evidence mode");
#endif
        std::cout.write(reinterpret_cast<const char*>(raw_.data()),static_cast<std::streamsize>(raw_.size()));
        p::require(bool(std::cout),"page reader exact evidence output");
    }
};
}
int main(int argc,char** argv) try {
    p::require(argc==3,"page reader explicit request and immutable artifact directory");
    const auto input=parse_request(std::filesystem::path(argv[1]));
    p::Reader reader(std::filesystem::absolute(std::filesystem::path(argv[2])));
    Output out;
    out.magic("OPLMPE01");out.word(1);out.word(input.filter?1:0);out.word(input.count);out.word(input.total);
    for(std::size_t i=0;i<input.count;++i) {
        const auto& q=input.groups[i];
        reader.set_generation(q.epoch,q.trust);
        const auto& g=reader.generation();
        out.magic("OPLMGR01");out.word(g.epoch);out.word(g.extent);out.word(q.count);
        out.bytes(g.root.digest);for(auto value:g.root.aggregate)out.word(value);
        for(std::size_t j=0;j<q.count;++j) {
            const auto key=input.keys[q.begin+j];
            const auto result=reader.lookup(key,input.filter);
            out.word(key);out.word(result.entry?result.entry->present?2:1:0);out.word(result.size);
            if(result.entry)out.bytes(result.entry->wire);
            out.bytes(std::span(result.record).first(result.size));
        }
    }
    out.magic("OPLMRF01");
    for(auto value:reader.receipt().values())out.word(value);
    out.finish();return 0;
} catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 2;}
