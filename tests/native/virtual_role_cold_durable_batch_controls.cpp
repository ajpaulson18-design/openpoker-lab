#define OPENPOKER_ROLE_COLD_APPEND_LOG
#define OPENPOKER_ROLE_COLD_COMPACT_APPEND
#define OPENPOKER_ROLE_COLD_SHARED_READS
#define OPENPOKER_ROLE_COLD_ROWS_TEST_HOOK
#define OPENPOKER_ROLE_COLD_DURABLE_BATCH
#include "../../native/virtual_role_cold_rows.hpp"
#include <iostream>
#include <fstream>
namespace c=openpoker::virtual_role_cold_rows;
static c::Record make(c::Shape s,std::uint64_t average) {
    c::Record r{};c::put(r,0,s.actor);c::put(r,8,s.holding);c::put(r,16,s.ordinal);c::put(r,24,s.source);c::put(r,32,s.actions);
    c::put(r,40+48,average);c::put(r,40+56,c::grid/2);c::put(r,40+64+56,c::grid/2);return r;
}
template<class F> static void rejects(F f) {try {f();}catch(const std::exception&){return;}throw std::runtime_error("control unexpectedly accepted");}
static std::vector<unsigned char> bytes(const std::filesystem::path& p) {
    std::ifstream in(p,std::ios::binary);return {std::istreambuf_iterator<char>(in),{}};
}
static c::BatchDigest candidate(const c::BatchSnapshot& s,const std::filesystem::path& path) {
    c::BatchHasher h;const std::array<unsigned char,16> domain{'O','P','L','-','C','O','L','D','-','B','A','T','C','H','0','1'};h.add(domain);
    h.word(s.absolute_end);h.word(s.extent);h.word(s.live_bytes);h.word(s.visible);h.word(s.entries.size());
    for(const auto& e:s.entries){h.word(e.shape.actor);h.word(e.shape.holding);h.word(e.shape.ordinal);h.word(e.shape.source);
        h.word(e.shape.actions);h.word(e.offset);h.word(e.size);h.word(e.present?1:0);}
    const auto data=bytes(path);h.add(data);return h.finish();
}
int main(int argc,char** argv) try {
    c::require(argc==2,"fresh scratch required");std::filesystem::path dir=argv[1];
    c::require(std::filesystem::create_directory(dir),"fresh scratch creation");const auto path=dir/"rows";
    c::Limits l;l.epochs=2;l.stage_rows=2;l.directory_rows=4;l.export_mask=0;l.lookups_per_stage=1;
    l.append_records=true;l.compact_append=true;l.shared_reads=true;
    // A persistent directory can be much larger than a batch's visits.
    // Distinct occupancy is not a replenished operation quota.
    auto wide=l;wide.directory_rows=1600;
    {
        c::Owner o(dir/"independent",wide,c::BatchPlan{0,1,1});
        c::require(o.reservation().lookup_calls==1 && o.reservation().write_records==1 &&
            o.reservation().file_bytes==c::record_bytes && o.reservation().metadata_bytes>=160*1600,
            "independent batch visit and directory reservation");
        const c::Shape key{0,0,0,0,2};o.begin(1);c::require(!o.lookup(key),"independent miss");
        o.stage(key,make(key,c::grid));o.commit(1);auto [image,mark]=o.close_batch();
        c::require(image.entries.size()==1 && image.absolute_end==1,"independent occupancy");
        std::cout<<"INDEPENDENT_FORECAST "<<o.reservation().work<<' '<<o.reservation().metadata_bytes<<' '
                 <<o.reservation().file_bytes<<' '<<o.reservation().write_records<<'\n';
    }
    auto invalid=wide;invalid.directory_rows=c::max_directory_rows+1;
    rejects([&]{c::Owner o(dir/"capacity-refused",invalid,c::BatchPlan{0,1,1});});
    c::require(!std::filesystem::exists(dir/"capacity-refused"),"capacity refusal before file creation");
    rejects([&]{c::Owner o(dir/"visit-refused",wide,c::BatchPlan{0,1,3});});
    c::require(!std::filesystem::exists(dir/"visit-refused"),"visit refusal before file creation");
    c::Shape a{0,0,0,0,2},b{1,1,1,1,2};auto r1=make(a,c::grid),r2=make(a,2*c::grid);
    c::BatchSnapshot snap; c::BatchDigest hash;
    {
        c::Owner o(path,l,c::BatchPlan{0,1});o.begin(1);c::require(!o.lookup(a)&&!o.lookup(b),"initial misses");
        o.stage(a,r1);o.stage(b,std::nullopt);o.commit(1);std::tie(snap,hash)=o.close_batch();
    }
    const auto prefix=bytes(path);c::require(snap.entries.size()==2 && snap.visible==1 && snap.absolute_end==1,"snapshot census");
    auto bad=snap;bad.entries[0].offset++;rejects([&]{c::Owner o(path,l,c::BatchPlan{1,1},bad,hash);});
    rejects([&]{c::Owner o(path,l,c::BatchPlan{1,1},bad,candidate(bad,path));});
    bad=snap;bad.entries[1]=bad.entries[0];rejects([&]{c::Owner o(path,l,c::BatchPlan{1,1},bad,hash);});
    rejects([&]{c::Owner o(path,l,c::BatchPlan{1,1},bad,candidate(bad,path));});
    rejects([&]{c::Owner o(path,l,c::BatchPlan{2,1},snap,hash);});
    const auto damaged=dir/"damaged";std::filesystem::copy_file(path,damaged);
    {std::fstream f(damaged,std::ios::in|std::ios::out|std::ios::binary);char ch=0;f.read(&ch,1);ch^=1;f.seekp(0);f.write(&ch,1);}
    rejects([&]{c::Owner o(damaged,l,c::BatchPlan{1,1},snap,hash);});
    const auto truncated=dir/"truncated-original";std::filesystem::copy_file(path,truncated);
    std::filesystem::resize_file(truncated,prefix.size()-1);
    rejects([&]{c::Owner o(truncated,l,c::BatchPlan{1,1},snap,hash);});
    rejects([&]{c::Owner o(dir/"bad-fresh",l,c::BatchPlan{1,1});});
    c::require(!std::filesystem::exists(dir/"bad-fresh"),"fresh rejection before file creation");
    const auto partial=dir/"partial";std::filesystem::copy_file(path,partial);
    {
        c::Owner o(partial,l,c::BatchPlan{1,1},snap,hash);o.begin(2);(void)o.lookup(a);
        o.short_next_append_for_control(7);rejects([&]{o.stage(a,r2);});
        c::require(o.failed() && o.append_receipt().committed_extent==prefix.size(),"failed batch preserves publication");
    }
    const auto failed_bytes=bytes(partial);c::require(failed_bytes.size()>prefix.size() &&
        std::equal(prefix.begin(),prefix.end(),failed_bytes.begin()),"failed batch preserves prefix bytes");
    rejects([&]{c::Owner o(partial,l,c::BatchPlan{1,1},snap,hash);});
    {
        c::Owner o(path,l,c::BatchPlan{1,1},snap,hash);o.begin(2);
        c::require(o.lookup(a)==r1 && !o.lookup(b),"reopened live and absent exact");
        o.stage(a,r2);o.commit(1);auto [next,digest]=o.close_batch();
        c::require(next.absolute_end==2 && next.visible==1 && digest!=hash,"next generation");
    }
    const auto after=bytes(path);c::require(after.size()>prefix.size() && std::equal(prefix.begin(),prefix.end(),after.begin()),"append preserves committed prefix");
    rejects([&]{c::Owner o(path,l,c::BatchPlan{1,1},snap,hash);}); // unknown suffix
    auto second=dir/"truncated";std::filesystem::copy_file(path,second);std::filesystem::resize_file(second,after.size()-1);
    rejects([&]{c::Owner o(second,l,c::BatchPlan{1,1},snap,hash);});
    // The sequential chain crosses the former T32 bound without widening a
    // per-batch quota, retaining exact absolute cumulative numeric bounds.
    const auto chain=dir/"chain";c::BatchSnapshot prior;c::BatchDigest trusted;
    for(std::uint64_t start=0;start<58;start+=2) {
        auto batch_limits=wide;if(start==32)batch_limits.export_mask=2;
        auto owner=start?std::make_unique<c::Owner>(chain,batch_limits,c::BatchPlan{start,2,3},prior,trusted):
                         std::make_unique<c::Owner>(chain,batch_limits,c::BatchPlan{0,2,3});
        for(std::uint64_t epoch=start+1;epoch<=start+2;++epoch) {
            owner->begin(epoch);auto old=owner->lookup(a);
            c::require((epoch==1&&!old)||(epoch>1&&old==make(a,(epoch-1)*c::grid)),"absolute cumulative prior");
            if(epoch==1){c::require(!owner->lookup(b),"chain second initial miss");owner->stage(b,make(b,c::grid));}
            owner->stage(a,make(a,epoch*c::grid));owner->commit(2);
        }
        if(start==32) {
            std::uint64_t exported=0;owner->visit_committed([&](const auto& row){
                ++exported;if(c::shape_of(row)==a)c::require(row==make(a,34*c::grid),"absolute epoch export");
                else c::require(row==make(b,c::grid),"untouched inherited export");});
            c::require(exported==2 && owner->receipt().hits==2 && owner->receipt().reads==4,"prior live export reads");
            std::cout<<"BATCH_RECEIPT "<<owner->reservation().work<<' '<<owner->receipt().work<<' '
                     <<owner->receipt().visible<<' '<<owner->receipt().hits<<' '<<owner->receipt().reads<<'\n';
        }
        std::tie(prior,trusted)=owner->close_batch();
        if(start==32){const auto& x=owner->batch_receipt();
            c::require(x.reopen_hash_bytes>0 && x.snapshot_hash_bytes>x.reopen_hash_bytes &&
                x.reopen_hash_entries==2 && x.snapshot_hash_entries==2 && x.restored_entries==2 &&
                x.validated_live_records==2,"batch exact reopen and snapshot accounting");
            std::cout<<"BATCH_HASH_RECEIPT "<<x.reopen_hash_bytes<<' '<<x.reopen_hash_entries<<' '
                <<x.snapshot_hash_bytes<<' '<<x.snapshot_hash_entries<<' '<<x.restored_entries<<' '
                <<x.validated_live_records<<'\n';}
    }
    c::require(prior.absolute_end==58,"absolute epoch 58");
    rejects([&]{c::Owner o(chain,l,c::BatchPlan{63,1},prior,trusted);});
    c::BatchHasher hasher;const std::array<unsigned char,3> abc{'a','b','c'};hasher.add(abc);
    c::require(hasher.finish()==c::BatchDigest{0x0d4d1c983fa580baULL,0xe9f6129fb697276aULL,
        0xb7c45a68142f214cULL,0xd1a2ffdb6fbb124bULL,0x2d79ab2a39c5877dULL,0x95cc3345ded552c2ULL,
        0x5a92f1dba88ad318ULL,0x239900d4ed8623b9ULL},"BLAKE2b known answer");
    std::cout<<"FINAL_CHAIN_HASH ";
    static const char digits[]="0123456789abcdef";
    for(const auto w:trusted)for(unsigned i=0;i<8;++i){auto x=(w>>(8*i))&255;std::cout<<digits[x>>4]<<digits[x&15];}
    std::cout<<'\n';
    std::cout<<"BLAKE2B_ABC ba80a53f981c4d0d6a2797b69f12f6e94c212f14685ac4b74b12bb6fdbffa2d17d87c5392aab792dc252d5de4533cc9518d38aa8dbf1925ab92386edd4009923\n";
    std::cout<<"BATCH_CONTROLS_PASS 58\n";return 0;
} catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
