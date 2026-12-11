#define OPENPOKER_ROLE_PROOF11_T56
#define OPENPOKER_ROLE_COLD_APPEND_LOG
#define OPENPOKER_ROLE_COLD_COMPACT_APPEND
#define OPENPOKER_ROLE_COLD_ROWS_TEST_HOOK
#include "../../native/virtual_role_cold_rows.hpp"

#include <iostream>
#include <string_view>

namespace {
namespace cold=openpoker::virtual_role_cold_rows;
namespace frame=cold::compact;
const cold::Shape a{0,0,0,0,2}, b{1,1,1,1,3};

cold::Record record(const cold::Shape& shape,bool signed_regrets=false) {
    cold::Record r{};
    cold::put(r,0,shape.actor);cold::put(r,8,shape.holding);cold::put(r,16,shape.ordinal);
    cold::put(r,24,shape.source);cold::put(r,32,shape.actions);
    for(std::size_t i=0;i<shape.actions;++i) {
        const auto at=cold::descriptor_bytes+i*cold::action_bytes;
        if(signed_regrets && i<2) {
            const auto high=std::uint64_t{1}<<45;
            cold::put(r,at+40,i?std::uint64_t{0}-high:high);
        }
        cold::put(r,at+48,i?0:cold::grid);
        cold::put(r,at+56,signed_regrets?(i?0:cold::grid):frame::share(shape.actions,i));
    }
    return r;
}
cold::Limits limits() {
    cold::Limits l;
    l.epochs=2;l.directory_rows=3;l.stage_rows=2;l.export_mask=2;
    l.append_records=true;l.compact_append=true;
    return l;
}
template<class Probe>
void refuses(Probe&& probe,std::string_view reason) {
    try {probe();}
    catch(const std::runtime_error& err) {
        cold::require(err.what()==reason,"compact control unexpected failure");
        return;
    }
    throw std::logic_error("compact control unexpectedly accepted");
}
void check_frames() {
    const auto raw=record(b);
    auto good=raw;
    const auto size=frame::pack(good,3);
    cold::require(size==57,"compact three-action frame size");
    auto bad=good;
    bad[32]|=128;
    refuses([&]{frame::unpack(bad,size);},"cold compact invalid frame tag");
    bad=good;
    refuses([&]{frame::unpack(bad,size-1);},"cold compact frame disagrees with indexed length");
    cold::Record redundant{};
    std::copy_n(raw.data(),32,redundant.data());
    redundant[32]=3U|(3U<<3);
    cold::put(redundant,33+48,cold::grid);
    refuses([&]{frame::unpack(redundant,33+3*56);},"cold compact noncanonical frame families");
    frame::unpack(good,size);
    cold::require(good==raw,"compact exact implicit policy remainder");
}
void successful(const std::filesystem::path& path) {
    const auto first=record(a), second=record(b), replacement=record(a,true);
    cold::Owner owner(path,limits());
    owner.begin(1);
    cold::require(!owner.lookup(a) && !owner.lookup(b),"compact initial misses");
    owner.stage(a,first);owner.stage(b,second);owner.commit(2);
    owner.begin(2);
    cold::require(owner.lookup(a)==first,"compact exact first published span");
    owner.stage(a,replacement);
    cold::require(owner.lookup(a)==first && owner.lookup(b)==second,"compact staged replacement stays private");
    owner.stage(b,std::nullopt);
    cold::require(owner.lookup(b)==second,"compact staged removal stays private");
    owner.commit(1);
    owner.visit_committed([&](const auto& found){
        cold::require(found==replacement,"compact exact post-publication span");
    });
    const auto& r=owner.receipt();const auto& s=owner.append_receipt();
    cold::require(r.commits==2 && r.visible==1 && r.reads==5 && r.read_bytes==373 &&
        r.writes==3 && r.write_bytes==267 && s.read_seeks==5 && s.write_seeks==2 &&
        s.committed_extent==267 && s.live_bytes==161,"compact exact published byte ledger");
    owner.finish();
    std::cout<<"COMPACT_CONTROL visibility 267 161 373\n";
}
void failed_write(const std::filesystem::path& path) {
    cold::Owner owner(path,limits());
    owner.begin(1);owner.stage(a,record(a));owner.commit(1);
    owner.begin(2);owner.stage(b,record(b));owner.short_next_append_for_control(17);
    refuses([&]{owner.stage(a,record(a,true));},"cold compact short pending write control");
    refuses([&]{owner.commit(2);},"cold row owner failed or closed");
    cold::require(owner.failed() && owner.receipt().commits==1 && owner.receipt().visible==1 &&
        owner.receipt().write_bytes==106 && owner.append_receipt().committed_extent==49 &&
        owner.append_receipt().live_bytes==49 && std::filesystem::file_size(path)==123,
        "compact partial private tail preserves published span");
    std::cout<<"COMPACT_CONTROL partial-write 123 49 106\n";
}
void failed_read(const std::filesystem::path& path) {
    cold::Owner owner(path,limits());
    owner.begin(1);owner.stage(a,record(a));owner.commit(1);
    owner.truncate_owned_file_for_control(48);
    owner.begin(2);
    refuses([&]{(void)owner.lookup(a);},"cold row short committed read");
    cold::require(owner.failed() && owner.receipt().commits==1 && owner.receipt().reads==0 &&
        owner.append_receipt().committed_extent==49 && std::filesystem::file_size(path)==48,
        "compact actual short read fails before another publication");
    std::cout<<"COMPACT_CONTROL short-read 48 49 0\n";
}
}
int main(int argc,char** argv) {
    try {
        cold::require(argc==2,"compact control requires fresh scratch");
        const auto path=std::filesystem::absolute(argv[1]);
        cold::require(std::filesystem::is_directory(path.parent_path()) && !std::filesystem::exists(path) &&
            !std::filesystem::is_symlink(path) && std::filesystem::create_directory(path),"compact control scratch");
        check_frames();
        std::cout<<"COMPACT_CONTROL frames 3\n";
        successful(path/"visibility.bin");
        failed_write(path/"partial-write.bin");
        failed_read(path/"short-read.bin");
        return 0;
    } catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 2;}
}
