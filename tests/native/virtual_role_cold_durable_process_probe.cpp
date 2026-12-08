#define OPENPOKER_ROLE_COLD_APPEND_LOG
#define OPENPOKER_ROLE_COLD_COMPACT_APPEND
#define OPENPOKER_ROLE_COLD_SHARED_READS
#define OPENPOKER_ROLE_COLD_DURABLE_BATCH
#include "../../native/virtual_role_durable_snapshot.hpp"
#include <fstream>
#include <iostream>
#include <string_view>
namespace c=openpoker::virtual_role_cold_rows;namespace d=openpoker::virtual_role_durable_snapshot;
static const c::Shape a{0,0,0,0,2}, absent{1,1,1,1,2};
static d::Identity identity(){d::Identity x;for(std::size_t i=0;i<32;++i){x.game[i]=static_cast<unsigned char>(i);x.profile[i]=static_cast<unsigned char>(32+i);x.seed[i]=static_cast<unsigned char>(255-i);}return x;}
static c::Limits limits(){c::Limits l;l.epochs=32;l.directory_rows=4;l.stage_rows=2;l.export_mask=0;l.lookups_per_stage=1;
    l.append_records=true;l.compact_append=true;l.shared_reads=true;return l;}
static c::Record record(std::uint64_t epoch){c::Record r{};c::put(r,0,a.actor);c::put(r,8,a.holding);c::put(r,16,a.ordinal);c::put(r,24,a.source);c::put(r,32,a.actions);
    c::put(r,40+48,epoch*c::grid);c::put(r,40+56,c::grid/2);c::put(r,40+64+56,c::grid/2);return r;}
static std::string hex(const d::Digest& digest){static constexpr char chars[]="0123456789abcdef";std::string s;for(auto w:digest)for(unsigned i=0;i<8;++i){auto b=(w>>(8*i))&255;s+=chars[b>>4];s+=chars[b&15];}return s;}
static d::Digest from_hex(std::string_view v){c::require(v.size()==128,"trusted digest hexadecimal extent");d::Digest out{};
    auto nibble=[](char x)->unsigned {if(x>='0'&&x<='9')return x-'0';if(x>='a'&&x<='f')return x-'a'+10;throw std::runtime_error("trusted digest lowercase hexadecimal");};
    for(std::size_t i=0;i<64;++i)out[i/8]|=std::uint64_t((nibble(v[2*i])<<4)|nibble(v[2*i+1]))<<(8*(i%8));
    return out;
}
static void write_fresh(const std::filesystem::path& path,std::span<const unsigned char> bytes){
    c::require(!std::filesystem::exists(path)&&!std::filesystem::is_symlink(path),"candidate manifest must be fresh");
    std::ofstream out(path,std::ios::binary|std::ios::out);c::require(bool(out),"candidate manifest open");
    out.write(reinterpret_cast<const char*>(bytes.data()),static_cast<std::streamsize>(bytes.size()));out.close();c::require(bool(out),"candidate manifest write");}
static std::vector<unsigned char> read_bounded(const std::filesystem::path& path){
    c::require(!std::filesystem::is_symlink(path)&&std::filesystem::is_regular_file(path),"manifest regular file");
    const auto n=std::filesystem::file_size(path);c::require(n>=d::fixed_bytes&&n<=d::max_bytes,"manifest file bounds");
    std::vector<unsigned char> b(static_cast<std::size_t>(n));std::ifstream in(path,std::ios::binary);in.read(reinterpret_cast<char*>(b.data()),static_cast<std::streamsize>(n));
    c::require(bool(in)&&in.peek()==std::char_traits<char>::eof(),"manifest exact file extent");return b;}
template<class F>static void reject(F f){try{f();}catch(const std::exception&){return;}throw std::runtime_error("manifest negative control accepted");}
static void negative_controls(const std::vector<unsigned char>& raw) {
    const auto good=d::digest(raw);auto altered=raw;altered.push_back(0);reject([&]{(void)d::decode(altered,d::digest(altered),identity(),32);});
    altered=raw;altered.pop_back();reject([&]{(void)d::decode(altered,d::digest(altered),identity(),32);});
    altered=raw;altered[d::fixed_bytes+56]=2;reject([&]{(void)d::decode(altered,d::digest(altered),identity(),32);});
    altered=raw;altered[0]^=1;reject([&]{(void)d::decode(altered,d::digest(altered),identity(),32);});
    auto wrong=good;wrong[0]^=1;reject([&]{(void)d::decode(raw,wrong,identity(),32);});
    reject([&]{(void)d::decode(raw,good,identity(),31);});auto other=identity();other.seed[0]^=1;
    reject([&]{(void)d::decode(raw,good,other,32);});
    c::require(d::encode(d::decode(raw,good,identity(),32))==raw,"canonical roundtrip");
}
static void advance(c::Owner& o,std::uint64_t first,std::uint64_t last){for(auto epoch=first;epoch<=last;++epoch){o.begin(epoch);auto old=o.lookup(a);
    c::require((epoch==1&&!old)||(epoch>1&&old==record(epoch-1)),"cross process exact previous record");
    if(epoch==1){c::require(!o.lookup(absent),"initial absent lookup");o.stage(absent,std::nullopt);}
    o.stage(a,record(epoch));o.commit(1);}}
int main(int argc,char** argv)try {
    c::require(argc>=3,"mode and directory required");const std::string_view mode=argv[1];const std::filesystem::path dir=std::filesystem::absolute(argv[2]);
    if(mode=="start"){
        c::require(argc==3 && std::filesystem::create_directory(dir),"fresh generation directory");
        c::Owner o(dir/"rows.bin",limits(),c::BatchPlan{0,32,33});advance(o,1,32);auto [snap,cold_hash]=o.close_batch();
        auto raw=d::encode({identity(),snap,cold_hash});negative_controls(raw);write_fresh(dir/"manifest32.bin",raw);
        std::cout<<"CANDIDATE 32 "<<hex(d::digest(raw))<<' '<<snap.extent<<' '<<snap.entries.size()<<"\nNEGATIVE_CONTROLS_PASS\n";return 0;
    }
    c::require((mode=="check"||mode=="resume") && argc==4,"check/resume trusted digest required");
    const auto raw=read_bounded(dir/"manifest32.bin");const auto trusted=from_hex(argv[3]);const auto m=d::decode(raw,trusted,identity(),32);
    if(mode=="check"){std::cout<<"MANIFEST_CHECK_PASS\n";return 0;}
    c::require(!std::filesystem::exists(dir/"manifest48.bin"),"candidate 48 must be fresh");
    c::Owner o(dir/"rows.bin",limits(),c::BatchPlan{32,16,16},m.snapshot,m.cold_digest);advance(o,33,48);
    auto [snap,cold_hash]=o.close_batch();const auto next=d::encode({identity(),snap,cold_hash});write_fresh(dir/"manifest48.bin",next);
    std::cout<<"CANDIDATE 48 "<<hex(d::digest(next))<<' '<<snap.extent<<' '<<snap.entries.size()<<' '<<o.receipt().hits<<"\n";return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
