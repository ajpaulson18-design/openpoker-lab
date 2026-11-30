#define OPENPOKER_ROLE_COLD_KERNEL_PROFILE
#define OPENPOKER_ROLE_COLD_APPEND_LOG
#define OPENPOKER_ROLE_COLD_ROWS_TEST_HOOK
#define OPENPOKER_ROLE_COLD_TRAINING_ENTRY openpoker_append_training
#include "virtual_role_proof9_cold_training_probe.cpp"

namespace {
namespace cl=openpoker::virtual_role_cold_rows;
const cl::Shape A{0,0,1,1,2},B{1,0,2,2,2};
cl::Record sample_record(const cl::Shape& shape,std::uint64_t average) {
    cl::Record out{};
    cl::put(out,0,shape.actor);cl::put(out,8,shape.holding);cl::put(out,16,shape.ordinal);
    cl::put(out,24,shape.source);cl::put(out,32,shape.actions);
    cl::put(out,40+48,average);
    cl::put(out,40+56,cl::grid/2);cl::put(out,40+64+56,cl::grid/2);
    return out;
}
void append_controls(const std::filesystem::path& arg) {
    const auto root=std::filesystem::absolute(arg);
    cl::require(std::filesystem::is_directory(root.parent_path()) && !std::filesystem::is_symlink(root.parent_path()) &&
        !std::filesystem::exists(root) && !std::filesystem::is_symlink(root) && std::filesystem::create_directory(root),
        "cold append control scratch fresh");
    const auto a1=sample_record(A,cl::grid),a2=sample_record(A,2*cl::grid),b1=sample_record(B,cl::grid);
    {
        cl::Owner owner(root/"sequential.bin",{2,4,2,3,2,true});
        owner.begin(1);
        cl::require(!owner.lookup(A) && !owner.lookup(B),"cold append initial missing rows");
        owner.stage(A,a1);owner.stage(B,std::nullopt);owner.commit(1);
        std::vector<cl::Record> first;
        owner.visit_committed([&](const auto& r){first.push_back(r);});
        cl::require(first==std::vector<cl::Record>{a1},"cold append first published image");
        owner.begin(2);
        cl::require(owner.lookup(A)==a1 && !owner.lookup(B),"cold append exact frozen read");
        owner.stage(A,a2);
        // Even a read after a pending append sees the old offset. It also
        // switches the stdio cursor; the next append must seek once.
        cl::require(owner.lookup(A)==a1,"cold append physical pending row is not visible");
        owner.stage(B,b1);owner.commit(2);
        std::vector<cl::Record> last;
        owner.visit_committed([&](const auto& r){last.push_back(r);});
        cl::require(last==std::vector<cl::Record>{a2,b1} &&
            owner.append_receipt().values()==std::array<std::uint64_t,4>{5,3,888,592} &&
            owner.receipt().visible==2 && owner.receipt().writes==3 && owner.receipt().commits==2,
            "cold append complete transaction and interleaved cursor census");
        owner.finish();
    }
    {
        cl::Owner owner(root/"empty-first.bin",{2,2,1,2,2,true});
        owner.begin(1);owner.stage(A,std::nullopt);owner.commit(0);
        cl::require(owner.append_receipt().committed_extent==0 && owner.receipt().writes==0,"cold append empty commit");
        owner.begin(2);cl::require(!owner.lookup(A),"cold append absent row remains absent");
        owner.stage(A,a1);owner.commit(1);
        std::size_t count=0;
        owner.visit_committed([&](const auto& r){cl::require(r==a1,"cold append empty first then record");++count;});
        cl::require(count==1 && owner.append_receipt().values()==std::array<std::uint64_t,4>{1,1,296,296},
            "cold append physical zero offset");
        owner.finish();
    }
    {
        cl::Owner owner(root/"wrong-projection.bin",{2,2,1,0,2,true});
        owner.begin(1);owner.stage(A,a1);owner.commit(1);
        owner.begin(2);owner.stage(A,a2);
        bool refused=false;
        try{owner.commit(2);}catch(const std::runtime_error& e){
            refused=std::string_view(e.what())=="cold row projected publication census";
        }
        cl::require(refused && owner.failed() && owner.receipt().commits==1 && owner.receipt().visible==1 &&
            owner.receipt().file_extent==592 && owner.append_receipt().committed_extent==296 &&
            owner.append_receipt().live_bytes==296,"cold append failed publication leaves current offset extent unchanged");
        bool poisoned=false;
        try{(void)owner.lookup(A);}catch(const std::runtime_error&){poisoned=true;}
        cl::require(poisoned,"cold append failed owner stays closed");
    }
    {
        cl::Owner owner(root/"short-read.bin",{2,2,1,0,2,true});
        owner.begin(1);owner.stage(A,a1);owner.commit(1);
        owner.truncate_owned_file_for_control(295);
        owner.begin(2);bool refused=false;
        try{(void)owner.lookup(A);}catch(const std::runtime_error& e){
            refused=std::string_view(e.what())=="cold row short committed read";
        }
        cl::require(refused && owner.failed() && owner.receipt().commits==1 && owner.receipt().visible==1 &&
            owner.append_receipt().committed_extent==296 && owner.receipt().writes==1,"cold append actual short read nonpublication");
    }
    {
        cl::Owner owner(root/"malformed.bin",{1,1,1,0,2,true});
        owner.begin(1);auto bad=a1;bad.back()=1;
        bool refused=false;
        try{owner.stage(A,bad);}catch(const std::runtime_error&){refused=true;}
        cl::require(refused && owner.failed() && owner.receipt().writes==0 && owner.receipt().commits==0 &&
            owner.append_receipt().committed_extent==0,"cold append invalid padding rejected before write");
    }
    std::cout<<"COLD_APPEND_CONTROLS_PASS 5 3 2 0\n";
}
}
int main(int argc,char** argv) {
    if(argc==3 && std::string_view(argv[1])=="--append-controls") {
        try{append_controls(std::filesystem::path(argv[2]));return 0;}
        catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 2;}
    }
    return openpoker_append_training(argc,argv);
}
