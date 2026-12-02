// Proof9 32-epoch cold-storage owner: exact supplied rows, not a trainer.
#define OPENPOKER_ROLE_COLD_ROWS_TEST_HOOK
#include "../../native/virtual_role_cold_rows.hpp"
#include <iostream>
#include <string_view>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif
namespace c=openpoker::virtual_role_cold_rows;
namespace fs=std::filesystem;
using c::require;
namespace {
constexpr std::uint64_t request_cap=32+c::max_epochs*(24+c::max_stage_rows*(56+2*c::record_bytes));
constexpr std::uint64_t image_rows=(5+32)*c::max_stage_rows;
constexpr std::uint64_t output_cap=8+12*8+c::max_epochs*(24+8+18*8)+2*24+c::record_bytes*image_rows;
static_assert(request_cap<8*1024*1024 && output_cap<8*1024*1024);

struct Input {
    c::BufferedFile file;
    std::uint64_t size,consumed=0;
    explicit Input(const fs::path& path):file(path,false),size(fs::file_size(path)) {
        require(size<=request_cap && size>=32,"cold row bounded input extent");
    }
    void take(unsigned char* p,std::size_t n) {
        require(n<=size-consumed && std::fread(p,1,n,file.get())==n,"cold row truncated input");
        consumed+=n;
    }
    void magic(std::string_view expected) {
        std::array<unsigned char,8> bytes{};require(expected.size()==8,"cold row fixed magic width");take(bytes.data(),bytes.size());
        require(std::equal(bytes.begin(),bytes.end(),expected.begin()),"cold row request magic");
    }
    std::uint64_t word() {
        std::array<unsigned char,8> bytes{};take(bytes.data(),bytes.size());
        std::uint64_t value=0;for(std::size_t i=0;i<8;++i)value|=std::uint64_t{bytes[i]}<<(8*i);return value;
    }
    c::Shape shape(){return {word(),word(),word(),word(),word()};}
    std::optional<c::Record> record(std::uint64_t present) {
        require(present<=1,"cold row presence flag");
        if(!present)return std::nullopt;
        c::Record r{};take(r.data(),r.size());return r;
    }
    void end(){require(consumed==size && std::fgetc(file.get())==EOF && !std::ferror(file.get()),"cold row trailing input");}
};
struct Output {
    c::BufferedFile file;
    std::uint64_t size=0;
    explicit Output(const fs::path& path):file(path,true){}
    void bytes(const unsigned char* p,std::size_t n) {
        require(n<=output_cap-size&&std::fwrite(p,1,n,file.get())==n,"cold row bounded private evidence write");size+=n;
    }
    void magic(std::string_view s){require(s.size()==8,"cold row fixed output magic");bytes(reinterpret_cast<const unsigned char*>(s.data()),s.size());}
    void word(std::uint64_t value) {
        std::array<unsigned char,8> data{};for(std::size_t i=0;i<8;++i)data[i]=static_cast<unsigned char>(value>>(8*i));bytes(data.data(),data.size());
    }
    template<std::size_t N> void words(const std::array<std::uint64_t,N>& v){for(auto n:v)word(n);}
    void record(const c::Record& r){bytes(r.data(),r.size());}
    void finish(){require(std::fflush(file.get())==0,"cold row private output flush");file.close();}
};
void fresh_directory(const fs::path& path) {
    require(path.is_absolute()&&fs::is_directory(path.parent_path())&&!fs::is_symlink(path.parent_path())&&
        !fs::exists(path)&&!fs::is_symlink(path)&&fs::create_directory(path),"cold row scratch directory must be fresh");
}
void train_storage(Input& input,const fs::path& scratch) {
    const auto version=input.word(),seed=input.word(),epochs=input.word();
    require(version==1&&seed<3&&epochs==c::max_epochs,"cold row fixed proof9 storage-only input contract");
    const c::Limits limits{};const auto f=c::forecast(limits);
    fresh_directory(scratch);
    c::Owner owner(scratch/"row-banks.bin",limits);
    Output out(scratch/"observations.bin");
    out.magic("OPLCRS01");
    out.words(std::array<std::uint64_t,12>{version,seed,epochs,c::record_bytes,f.work,f.metadata_bytes,f.numeric_bytes,
        f.file_bytes,f.lookup_calls,f.read_records,f.write_records,f.export_rows});
    for(std::uint64_t epoch=1;epoch<=epochs;++epoch) {
        input.magic("OPLCRE01");const auto step=input.word(),count=input.word();
        require(step==epoch&&count>0&&count<=limits.stage_rows,"cold row bounded supplied epoch geometry");
        owner.begin(epoch);
        for(std::uint64_t i=0;i<count;++i) {
            const auto shape=input.shape();const auto old_flag=input.word(),new_flag=input.word();
            const auto before=input.record(old_flag),after=input.record(new_flag);
            require(owner.lookup(shape)==before,"cold row exact frozen image before stage");
            owner.stage(shape,after);
            require(owner.lookup(shape)==before,"cold row staged bank not visible before commit");
        }
        owner.commit();
        out.magic("OPLCRP01");out.word(epoch);out.word(count);
        if(epoch==5||epoch==32) {
            out.magic("OPLCRI01");out.word(epoch);out.word(owner.receipt().visible);
            owner.visit_committed([&](const c::Record& row){out.record(row);});
        }
        out.magic("OPLCRR01");out.words(owner.receipt().values());
    }
    input.end();out.finish();owner.finish();
    require(fs::file_size(scratch/"observations.bin")==out.size&&!owner.failed()&&owner.receipt().commits==epochs,
        "cold row complete private evidence and committed owner");
    const auto& r=owner.receipt();
    std::cout<<"COLD_ROWS_PASS "<<seed<<' '<<r.commits<<' '<<r.directory<<' '<<r.visible<<' '<<r.writes<<' '
        <<r.reads<<' '<<r.file_extent<<' '<<r.work<<'\n';
}
c::Record average_record(const c::Shape& shape,std::uint64_t times) {
    c::Record row{};
    const std::array<std::uint64_t,5> fields{shape.actor,shape.holding,shape.ordinal,shape.source,shape.actions};
    for(std::size_t i=0;i<fields.size();++i)c::put(row,i*8,fields[i]);
    require(shape.actions==4,"cold control root width");
    for(std::size_t i=0;i<4;++i) {
        c::put(row,40+64*i+48,times*(c::grid/4));c::put(row,40+64*i+56,c::grid/4);
    }
    return row;
}
template<class Action> void refuse(c::Owner& owner,Action&& action,std::string_view expected) {
    try{action();}catch(const std::exception& e){
        require(owner.failed()&&std::string_view(e.what())==expected,"cold row unexpected refusal");return;
    }
    throw std::runtime_error("cold row invalid control was accepted");
}
void controls(const fs::path& scratch) {
    fresh_directory(scratch);
    const c::Shape a{0,0,0,0,4},b{0,1,0,0,4},changed{0,0,0,1,4};
    const auto first=average_record(a,1),second=average_record(a,2),fourth=average_record(a,3);
    {
        c::Owner owner(scratch/"transaction.bin",{4,2,1,15});
        for(std::uint64_t e=1;e<=4;++e) {
            owner.begin(e);
            const std::optional<c::Record> before=e==2?std::optional{first}:e==3?std::optional{second}:std::nullopt;
            const std::optional<c::Record> after=e==1?std::optional{first}:e==2?std::optional{second}:e==4?std::optional{fourth}:std::nullopt;
            require(owner.lookup(a)==before,"cold control initial committed row");
            owner.stage(a,after);require(owner.lookup(a)==before,"cold control frozen bank");
            owner.commit();std::uint64_t count=0;
            owner.visit_committed([&](const c::Record& row){require(after&&row==*after,"cold control exact published replacement");++count;});
            require(count==static_cast<std::uint64_t>(after.has_value()),"cold control tombstone visibility");
        }
        owner.finish();
        const auto& r=owner.receipt();
        require(r.commits==4&&r.directory==1&&r.visible==1&&r.writes==3&&r.exports==4&&r.flushes==4,
            "cold control exact transaction counters");
    }
    {
        c::Owner owner(scratch/"duplicate.bin",{2,2,2,2});owner.begin(1);owner.stage(a,first);
        refuse(owner,[&]{owner.stage(a,first);},"cold row duplicate pending stage");
        require(owner.receipt().writes==1&&owner.receipt().commits==0,"cold duplicate before publication");
    }
    {
        c::Owner owner(scratch/"shape.bin",{2,1,1,2});owner.begin(1);owner.stage(a,first);owner.commit();owner.begin(2);
        refuse(owner,[&]{(void)owner.lookup(changed);},"cold row changed immutable descriptor");
        require(owner.receipt().reads==0&&owner.receipt().commits==1,"cold shape before read");
    }
    {
        c::Owner owner(scratch/"directory.bin",{2,1,1,2});owner.begin(1);owner.stage(a,first);owner.commit();owner.begin(2);
        refuse(owner,[&]{owner.stage(b,average_record(b,1));},"cold row directory cap before allocation");
        require(owner.receipt().directory==1&&owner.receipt().writes==1&&owner.receipt().commits==1,"cold directory before allocation");
    }
    {
        c::Owner owner(scratch/"partition.bin",{1,1,1,1});owner.begin(1);auto invalid=first;c::put(invalid,96,c::grid/4+1);
        refuse(owner,[&]{owner.stage(a,invalid);},"cold row cumulative average or policy partition bound");
        require(owner.receipt().directory==0&&owner.receipt().writes==0,"cold invalid partition before write");
    }
    {
        c::Owner owner(scratch/"regret.bin",{1,1,1,1});owner.begin(1);auto invalid=first;c::put(invalid,80,std::uint64_t{2}<<49);
        refuse(owner,[&]{owner.stage(a,invalid);},"cold row cumulative signed regret bound");
        require(owner.receipt().directory==0&&owner.receipt().writes==0,"cold invalid regret before write");
    }
    {
        c::Owner owner(scratch/"export.bin",{2,1,1,2});owner.begin(1);owner.stage(a,first);owner.commit();
        refuse(owner,[&]{owner.visit_committed([](const c::Record&){});},"cold row export outside explicit schedule");
        require(owner.receipt().exports==0&&owner.receipt().reads==0,"cold early export before read");
    }
    // Exact signed boundary with raw six-limb two's complement, and
    // unused-menu padding guard, without adding any retained numeric rows.
    {
        auto pos=first,neg=first;
        c::put(pos,80,std::uint64_t{1}<<49);
        c::put(neg,80,std::uint64_t{0}-(std::uint64_t{1}<<49));
        c::validate_record(pos,a,1);c::validate_record(neg,a,1);
        c::Owner owner(scratch/"negative.bin",{1,1,1,1});owner.begin(1);
        c::put(neg,80,std::uint64_t{0}-(std::uint64_t{2}<<49));
        refuse(owner,[&]{owner.stage(a,neg);},"cold row cumulative signed regret bound");
        require(owner.receipt().directory==0&&owner.receipt().writes==0,"cold negative regret before write");
    }
    {
        const c::Shape narrow{0,0,0,0,2};auto invalid=first;
        c::put(invalid,32,2);c::put(invalid,88,c::grid/2);c::put(invalid,152,c::grid/2);
        c::put(invalid,96,c::grid/2);c::put(invalid,160,c::grid/2);
        c::Owner owner(scratch/"padding.bin",{1,1,1,1});owner.begin(1);
        refuse(owner,[&]{owner.stage(narrow,invalid);},"cold row retained partition or unused padding");
        require(owner.receipt().directory==0&&owner.receipt().writes==0,"cold padding before write");
    }
    {
        c::Owner owner(scratch/"short-read.bin",{2,1,1,2});owner.begin(1);owner.stage(a,first);owner.commit();
        owner.truncate_owned_file_for_control(c::record_bytes);
        owner.begin(2);
        refuse(owner,[&]{(void)owner.lookup(a);},"cold row short committed read");
        require(owner.receipt().reads==0&&owner.receipt().commits==1&&owner.receipt().writes==1,
            "cold short read fails before any new publication");
    }
    std::cout<<"COLD_ROWS_CONTROLS_PASS 10 4 3 0\n";
}
}
int main(int argc,char** argv) {
    try {
        require(argc==3,"cold row explicit input and scratch");
        const fs::path scratch(argv[2]);
        if(std::string_view(argv[1])=="--controls"){controls(scratch);return 0;}
        Input input{fs::path(argv[1])};input.magic("OPLCRI01");
        train_storage(input,scratch);return 0;
    }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 2;}
}
