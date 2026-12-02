#define OPENPOKER_ROLE_COLD_SHARED_READS
#define main preserved_compact_controls_main
#include "virtual_role_proof11_t56_append_controls_probe.cpp"
#undef main

namespace {
cold::Limits shared_limits() {
    auto l=limits();
    l.lookups_per_stage=1;l.shared_reads=true;
    return l;
}
void check_admission(const std::filesystem::path& path) {
    auto l=shared_limits();
    const auto expected=cold::forecast(l);
    cold::require(expected.lookup_calls==4 && expected.read_records==4 &&
        expected.export_rows==3 && expected.export_calls==1,"shared compact exact reservation");
    for(const auto bad:std::array<unsigned,4>{0,1,2,3}) {
        auto broken=l;
        if(bad==0)broken.export_mask=1;
        if(bad==1)broken.export_mask=3;
        if(bad==2)broken.lookups_per_stage=2;
        if(bad==3)broken.compact_append=false;
        refuses([&]{cold::Owner owner(path,broken);},
            "cold shared reads require compact backing and one terminal export");
        cold::require(!std::filesystem::exists(path),"shared invalid admission must precede file creation");
    }
    std::cout<<"SHARED_CONTROL admission 4 4 3\n";
}
void saturated(const std::filesystem::path& path) {
    const auto first=record(a),second=record(b),replacement=record(a,true);
    cold::Owner owner(path,shared_limits());
    owner.begin(1);
    cold::require(!owner.lookup(a)&&!owner.lookup(b),"shared first misses");
    owner.stage(a,first);owner.stage(b,second);owner.commit(2);
    owner.begin(2);
    cold::require(owner.lookup(a)==first&&owner.lookup(b)==second,"shared original row readback");
    owner.stage(a,replacement);owner.stage(b,second);owner.commit(2);
    unsigned count=0;
    owner.visit_committed([&](const auto& raw){
        cold::require((count==0&&raw==replacement)||(count==1&&raw==second),"shared exact final export");
        ++count;
    });
    const auto& r=owner.receipt();
    const auto& s=owner.append_receipt();
    cold::require(count==2&&r.commits==2&&r.lookups==4&&r.hits==2&&r.misses==2&&
        r.reads==owner.reservation().read_records&&r.reads==4&&r.read_bytes==324&&
        r.writes==4&&r.write_bytes==324&&s.committed_extent==324&&s.live_bytes==218,
        "shared terminal export exactly saturates read cap");
    owner.finish();
    std::cout<<"SHARED_CONTROL saturated 4 324 218\n";
}
void credit_failure(const std::filesystem::path& path,bool prior) {
    cold::Owner owner(path,shared_limits());
    owner.begin(1);
    if(prior) {
        cold::require(!owner.lookup(a),"shared prior insertion miss");
        owner.stage(a,record(a));owner.commit(1);
        owner.begin(2);
        cold::require(owner.lookup(a)==record(a),"shared prior hit");
        owner.stage(b,record(b));
    } else owner.stage(a,record(a));
    refuses([&]{owner.commit();},"cold shared read publication exceeds lookup credits");
    refuses([&]{owner.commit();},"cold row owner failed or closed");
    const auto& r=owner.receipt();
    const auto& s=owner.append_receipt();
    cold::require(owner.failed()&&r.commits==static_cast<unsigned>(prior)&&
        r.visible==static_cast<unsigned>(prior)&&s.committed_extent==(prior?49U:0U)&&
        r.file_extent==(prior?106U:49U)&&s.live_bytes==(prior?49U:0U),
        "shared rejected publication preserves prior extent");
    std::cout<<"SHARED_CONTROL "<<(prior?"hit-credit":"no-credit")<<' '<<s.committed_extent<<' '<<r.file_extent<<'\n';
}
void early_export(const std::filesystem::path& path) {
    cold::Owner owner(path,shared_limits());
    owner.begin(1);cold::require(!owner.lookup(a),"shared first miss");
    owner.stage(a,record(a));owner.commit(1);
    refuses([&]{owner.visit_committed([](const auto&){});},"cold row export outside explicit schedule");
    cold::require(owner.failed()&&owner.receipt().reads==0&&owner.append_receipt().committed_extent==49,
        "shared early export fails before physical I/O");
    std::cout<<"SHARED_CONTROL early-export 49 0\n";
}
void shared_partial_write(const std::filesystem::path& path) {
    cold::Owner owner(path,shared_limits());
    owner.begin(1);cold::require(!owner.lookup(a),"shared first miss");
    owner.stage(a,record(a));owner.commit(1);
    owner.begin(2);cold::require(!owner.lookup(b),"shared pending miss");owner.stage(b,record(b));
    cold::require(owner.lookup(a)==record(a),"shared pending hit");
    owner.short_next_append_for_control(17);
    refuses([&]{owner.stage(a,record(a,true));},"cold compact short pending write control");
    refuses([&]{owner.commit(2);},"cold row owner failed or closed");
    const auto& r=owner.receipt();
    cold::require(owner.failed()&&r.commits==1&&r.lookups==3&&r.hits==1&&r.reads==1&&r.visible==1&&
        r.write_bytes==106&&owner.append_receipt().committed_extent==49&&
        owner.append_receipt().live_bytes==49&&std::filesystem::file_size(path)==123,
        "shared partial write consumes no publication credit");
    std::cout<<"SHARED_CONTROL short-write 123 49 1\n";
}
void shared_short_read(const std::filesystem::path& path) {
    cold::Owner owner(path,shared_limits());
    owner.begin(1);cold::require(!owner.lookup(a),"shared first miss");
    owner.stage(a,record(a));owner.commit(1);
    owner.truncate_owned_file_for_control(48);
    owner.begin(2);
    refuses([&]{(void)owner.lookup(a);},"cold row short committed read");
    cold::require(owner.failed()&&owner.receipt().commits==1&&owner.receipt().reads==0&&
        owner.append_receipt().committed_extent==49&&std::filesystem::file_size(path)==48,
        "shared short read fails without consuming another published extent");
    std::cout<<"SHARED_CONTROL short-read 48 49 0\n";
}
}
int main(int argc,char** argv) {
    try {
        cold::require(argc==2,"shared control requires fresh scratch");
        const auto path=std::filesystem::absolute(argv[1]);
        cold::require(std::filesystem::is_directory(path.parent_path())&&!std::filesystem::exists(path)&&
            !std::filesystem::is_symlink(path)&&std::filesystem::create_directory(path),"shared control scratch");
        check_admission(path/"invalid.bin");
        saturated(path/"saturated.bin");
        credit_failure(path/"no-credit.bin",false);
        credit_failure(path/"hit-credit.bin",true);
        early_export(path/"early-export.bin");
        shared_partial_write(path/"short-write.bin");
        shared_short_read(path/"short-read.bin");
        return 0;
    } catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 2;}
}
