#pragma once
#if defined(OPENPOKER_ROLE_COLD_SEQUENTIAL_REOPEN) && (!defined(OPENPOKER_ROLE_COLD_DURABLE_TRAINING) || !defined(OPENPOKER_ROLE_DURABLE_INTERMEDIATE_CONTINUATION))
#error "sequential reopen requires the named intermediate durable trainer"
#endif
// Exact fixed-row cold backing for the sampled proof9 role directory.
// This is a storage owner, not a training or quality admission.
#if defined(OPENPOKER_ROLE_COLD_DURABLE_TRAINING) && !defined(OPENPOKER_ROLE_COLD_DURABLE_BATCH)
#error "durable training requires cold durable batch ownership"
#endif
#ifdef OPENPOKER_ROLE_COLD_DURABLE_BATCH
#if !defined(OPENPOKER_ROLE_COLD_APPEND_LOG) || !defined(OPENPOKER_ROLE_COLD_COMPACT_APPEND)
#error "durable batch requires compact append"
#endif
#include "role_ticket_stream.hpp"
#include <span>
#endif
#include <algorithm>
#include <array>
#include <bit>
#include <compare>
#ifdef OPENPOKER_ROLE_COLD_COMPACT_APPEND
#include "virtual_role_cold_compact_frame.hpp"
#endif
#include <cstdio>
#ifdef OPENPOKER_ROLE_COLD_LIMB_KERNEL
#include <cstring>
#endif
#ifdef OPENPOKER_ROLE_COLD_KERNEL_PROFILE
#include "virtual_role_cold_profile.hpp"
#endif
#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <limits>
#include <map>
#include <memory>
#include <optional>
#include <stdexcept>
#include <utility>
#include <vector>
#ifdef OPENPOKER_ROLE_COLD_ROWS_TEST_HOOK
#ifdef _WIN32
#include <io.h>
#else
#include <unistd.h>
#endif
#endif

namespace openpoker::virtual_role_cold_rows {
#ifdef OPENPOKER_ROLE_COLD_KERNEL_PROFILE
namespace phase=virtual_role_cold_profile;
#endif
inline constexpr std::uint64_t grid=std::uint64_t{1}<<52;
inline constexpr std::size_t record_bytes=296,descriptor_bytes=40,action_bytes=64;
#ifdef OPENPOKER_ROLE_COLD_COMPACT_APPEND
namespace compact = virtual_role_cold_compact_frame;
static_assert(compact::fixed==record_bytes && compact::descriptor==descriptor_bytes &&
    compact::cell_bytes==action_bytes && compact::grid==grid);
#endif
#ifdef OPENPOKER_ROLE_PROOF11_T56
inline constexpr std::uint64_t max_epochs=56;
#else
inline constexpr std::uint64_t max_epochs=32;
#endif
inline constexpr std::uint64_t max_stage_rows=203,max_directory_rows=32*max_stage_rows;
inline constexpr std::uint64_t numeric_buffer_bytes=8*record_bytes+3*4096+512;
inline constexpr std::uint64_t work_cap=500000000;
inline void require(bool ok,const char* msg) {if(!ok)throw std::runtime_error(msg);}

struct Shape {
    std::uint64_t actor=0,holding=0,ordinal=0,source=0,actions=0;
    auto operator<=>(const Shape&) const=default;
};
struct Key {
    std::uint64_t actor=0,holding=0,ordinal=0;
    auto operator<=>(const Key&) const=default;
};
inline Key key(const Shape& s) {return {s.actor,s.holding,s.ordinal};}
inline void validate_shape(const Shape& s, std::uint64_t holding_count=2) {
    require(s.actor<2 && s.holding<holding_count && (s.ordinal>>33)<1105 && s.source<388 &&
        s.actions>=2 && s.actions<=4,"cold row fixed proof9 descriptor bounds");
}
using Record=std::array<unsigned char,record_bytes>;
inline std::uint64_t word(const Record& r,std::size_t offset) {
    require(offset<=r.size()-8,"cold row fixed field offset");
    std::uint64_t n=0;
#ifdef OPENPOKER_ROLE_COLD_LIMB_KERNEL
    if constexpr(std::endian::native==std::endian::little) {
        std::memcpy(&n,r.data()+offset,8);return n;
    }
#endif
    for(std::size_t i=0;i<8;++i)n|=std::uint64_t{r[offset+i]}<<(8*i);
    return n;
}
inline void put(Record& r,std::size_t offset,std::uint64_t n) {
    require(offset<=r.size()-8,"cold row fixed field offset");
#ifdef OPENPOKER_ROLE_COLD_LIMB_KERNEL
    if constexpr(std::endian::native==std::endian::little) {
        std::memcpy(r.data()+offset,&n,8);return;
    }
#endif
    for(std::size_t i=0;i<8;++i)r[offset+i]=static_cast<unsigned char>(n>>(8*i));
}
inline Shape shape_of(const Record& r) {
    return {word(r,0),word(r,8),word(r,16),word(r,24),word(r,32)};
}
inline bool nonzero(const Record& r,std::size_t offset,std::size_t count) {
    require(offset<=r.size() && count<=r.size()-offset,"cold row byte range");
    return std::any_of(r.begin()+static_cast<std::ptrdiff_t>(offset),
                       r.begin()+static_cast<std::ptrdiff_t>(offset+count),[](auto c){return c!=0;});
}
inline bool regret_bound(const Record& r,std::size_t offset,std::uint64_t epoch) {
    std::array<std::uint64_t,6> limbs{};
    for(std::size_t i=0;i<limbs.size();++i)limbs[i]=word(r,offset+8*i);
    if(limbs.back()>>63) {
        std::uint64_t carry=1;
        for(auto& lane:limbs) {lane=~lane;const auto old=lane;lane+=carry;carry=static_cast<std::uint64_t>(carry&&lane<old);}
    }
    // 16 * epoch * 2^365 == epoch * 2^369. Six limbs are
    // signed two's complement; the absolute bound has only limb five set.
    const auto upper=epoch<<49;
    return limbs.back()<upper || (limbs.back()==upper &&
        std::all_of(limbs.begin(),limbs.end()-1,[](auto n){return n==0;}));
}
#ifdef OPENPOKER_ROLE_COLD_LIMB_KERNEL
// Compare the signed wire directly with +/- epoch*2^369. For a negative
// wire, its high word must be at least the high word of -bound. For a
// nonnegative wire, equality at the high word requires all lower words zero.
// Fuse the retained-regret test into the same six-word scan.
inline bool limb_regret_bound(const Record& r,std::size_t at,std::uint64_t epoch,bool& nonzero_regret) {
    std::uint64_t low=0;
    for(std::size_t i=0;i<5;++i)low|=word(r,at+8*i);
    const auto high=word(r,at+40),upper=epoch<<49;
    nonzero_regret=(high|low)!=0;
    return high>>63?high>=std::uint64_t{0}-upper:high<upper || (high==upper&&!low);
}
#endif
inline void validate_record(const Record& r,const Shape& s,std::uint64_t epoch,std::uint64_t holding_count=2) {
#ifdef OPENPOKER_ROLE_COLD_KERNEL_PROFILE
    const phase::Measure timer(phase::Phase::validate);
#endif
    validate_shape(s,holding_count);
    require(shape_of(r)==s && epoch>0 && epoch<=
#ifdef OPENPOKER_ROLE_COLD_DURABLE_BATCH
        63
#else
        max_epochs
#endif
        ,"cold row exact immutable descriptor and lifetime");
    std::uint64_t avg=0,policy=0;bool retained=false;
    for(std::size_t i=0;i<s.actions;++i) {
        const auto at=descriptor_bytes+i*action_bytes;
#ifdef OPENPOKER_ROLE_COLD_LIMB_KERNEL
        bool present=false;
        require(limb_regret_bound(r,at,epoch,present),"cold row cumulative signed regret bound");
#else
        require(regret_bound(r,at,epoch),"cold row cumulative signed regret bound");
#endif
        const auto a=word(r,at+48),p=word(r,at+56);
        require(a<=epoch*grid-avg && p<=grid-policy,"cold row cumulative average or policy partition bound");
        avg+=a;policy+=p;
#ifdef OPENPOKER_ROLE_COLD_LIMB_KERNEL
        retained=retained || a!=0 || present;
#else
        retained=retained || a!=0 || nonzero(r,at,48);
#endif
    }
    require(policy==grid && retained && !nonzero(r,descriptor_bytes+s.actions*action_bytes,
        record_bytes-descriptor_bytes-s.actions*action_bytes),"cold row retained partition or unused padding");
}

struct CloseFile {void operator()(std::FILE* p) const noexcept {if(p)std::fclose(p);}};
class BufferedFile final {
    std::array<char,4096> buffer_{};
    std::unique_ptr<std::FILE,CloseFile> file_;
public:
    BufferedFile(const std::filesystem::path& path,bool write,bool update=false
#ifdef OPENPOKER_ROLE_COLD_DURABLE_BATCH
                 ,bool existing_update=false
#endif
                 ) {
        require(!std::filesystem::is_symlink(path),"cold row file is symlink");
        if(write) require(!std::filesystem::exists(path),"cold row file must be fresh");
        else require(std::filesystem::is_regular_file(path),"cold row input must be regular");
        std::FILE* opened=nullptr;
#ifdef _WIN32
        require(_wfopen_s(&opened,path.c_str(),write?(update?L"w+b":L"wb"):
#ifdef OPENPOKER_ROLE_COLD_DURABLE_BATCH
                (existing_update?L"r+b":L"rb")
#else
                L"rb"
#endif
                )==0 && opened,
            "cold row file open");
#else
        opened=std::fopen(path.c_str(),write?(update?"w+b":"wb"):
#ifdef OPENPOKER_ROLE_COLD_DURABLE_BATCH
                (existing_update?"r+b":"rb")
#else
                "rb"
#endif
                );
        require(opened!=nullptr,"cold row file open");
#endif
        file_.reset(opened);
        require(std::setvbuf(file_.get(),buffer_.data(),_IOFBF,buffer_.size())==0,"cold row explicit file buffer");
    }
    [[nodiscard]] std::FILE* get() const noexcept {return file_.get();}
    void close() {
        auto* p=file_.release();
        require(p && std::fclose(p)==0,"cold row file close");
    }
    BufferedFile(const BufferedFile&)=delete;
    BufferedFile& operator=(const BufferedFile&)=delete;
};

struct Limits {
    std::uint64_t epochs=max_epochs,directory_rows=max_directory_rows,stage_rows=max_stage_rows;
    std::uint64_t export_mask=(std::uint64_t{1}<<4)|(std::uint64_t{1}<<31);
    std::uint64_t lookups_per_stage=2;
#ifdef OPENPOKER_ROLE_COLD_APPEND_LOG
    bool append_records=false;
#endif
#ifdef OPENPOKER_ROLE_COLD_BUDGET32
    // Zero preserves the old fully reserved lifetime product.
    std::uint64_t cumulative_stages=0;
#endif
    std::uint64_t holding_count=2;
#ifdef OPENPOKER_ROLE_COLD_COMPACT_APPEND
    bool compact_append=false;
#endif
#ifdef OPENPOKER_ROLE_COLD_SHARED_READS
    bool shared_reads=false;
#endif
#ifdef OPENPOKER_ROLE_FULL52_UNIFORM
    bool named_full52_uniform=false;
#endif
    bool operator==(const Limits&) const=default;
};
struct Forecast {
    std::uint64_t work=0,metadata_bytes=0,numeric_bytes=numeric_buffer_bytes,file_bytes=0,
        lookup_calls=0,read_records=0,write_records=0,export_rows=0,export_calls=0;
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
    bool operator==(const Forecast&) const=default;
#endif
};
inline std::uint64_t map_work(std::uint64_t rows) {return 128+32*std::bit_width(rows+1);}
inline constexpr std::uint64_t record_work=16*record_bytes+512;
#ifdef OPENPOKER_ROLE_COLD_COMPACT_APPEND
// The conservative record charge covers fixed-field validation and in-place
// framing, with at most four byte passes reserved for physical transfer.
static_assert(12*record_bytes+4*compact::maximum+512<=record_work);
#endif
inline Forecast forecast(const Limits& l) {
    require(l.epochs>0 && l.epochs<=max_epochs && l.directory_rows>0 && l.directory_rows<=max_directory_rows &&
        l.stage_rows>0 && l.stage_rows<=max_stage_rows && l.stage_rows<=l.directory_rows &&
        l.directory_rows<=l.epochs*l.stage_rows && !(l.export_mask>>l.epochs) &&
        (l.lookups_per_stage==1 || l.lookups_per_stage==2),"cold row bounded limits");
#ifdef OPENPOKER_ROLE_PROOF11_EXPANDED
    require(l.holding_count==2 || (l.holding_count==3 && l.cumulative_stages && l.epochs==max_epochs)
#ifdef OPENPOKER_ROLE_FULL52_UNIFORM
        || (l.holding_count==1326 && l.named_full52_uniform && l.cumulative_stages && l.epochs==32)
#endif
        ,
            "cold row admitted holding dimensions");
#else
    require(l.holding_count==2,"cold row admitted holding dimensions");
#endif
#ifdef OPENPOKER_ROLE_FULL52_UNIFORM
    require(!l.named_full52_uniform || (l.holding_count==1326 && l.cumulative_stages && l.epochs==32 &&
        l.compact_append && l.shared_reads && l.append_records && l.lookups_per_stage==1 &&
        (l.export_mask==(std::uint64_t{1}<<31)
#ifdef OPENPOKER_ROLE_COLD_DURABLE_BATCH
        || l.export_mask==0
#endif
        )),"cold full52 uniform named contract");
#endif
#ifdef OPENPOKER_ROLE_COLD_COMPACT_APPEND
    require(!l.compact_append || l.append_records,"cold compact backing requires append ownership");
#endif
#ifdef OPENPOKER_ROLE_COLD_SHARED_READS
    require(!l.shared_reads || (l.compact_append && l.append_records &&
        l.lookups_per_stage==1 && (l.export_mask==(std::uint64_t{1}<<(l.epochs-1))
#ifdef OPENPOKER_ROLE_COLD_DURABLE_BATCH
        || l.export_mask==0
#endif
        )),
        "cold shared reads require compact backing and one terminal export");
#endif
    auto stage_total=l.epochs*l.stage_rows;
#ifdef OPENPOKER_ROLE_COLD_BUDGET32
    if(l.cumulative_stages) {
        require(l.append_records && l.cumulative_stages>=l.stage_rows &&
            l.cumulative_stages<=stage_total && l.directory_rows<=l.cumulative_stages,
            "cold cumulative append lifetime");
        stage_total=l.cumulative_stages;
    }
#endif
    Forecast f;
    f.metadata_bytes=160*l.directory_rows+16*l.stage_rows+4096;
    f.file_bytes=2*l.directory_rows*record_bytes;
    f.lookup_calls=l.lookups_per_stage*stage_total;
    f.write_records=stage_total;
#ifdef OPENPOKER_ROLE_COLD_APPEND_LOG
    // Every retained stage appends exactly one immutable record; file growth
    // is bounded by cumulative stage visits, not by current visible rows.
    if(l.append_records)f.file_bytes=f.write_records*record_bytes;
#endif
    for(std::uint64_t i=1;i<=l.epochs;++i) if(l.export_mask&(std::uint64_t{1}<<(i-1))) {
        ++f.export_calls;f.export_rows+=std::min(l.directory_rows,i*l.stage_rows);
    }
    f.read_records=f.lookup_calls+f.export_rows;
#ifdef OPENPOKER_ROLE_COLD_SHARED_READS
    if(l.shared_reads)f.read_records=f.lookup_calls;
#endif
    const auto m=map_work(l.directory_rows);
    f.work=512+256*l.epochs+f.lookup_calls*(m+128)+f.write_records*(m+1024)+
        (f.read_records+f.write_records)*record_work+1024*l.epochs+128*stage_total+
        f.export_calls*256+128*f.export_rows;
    require(f.work<=work_cap && f.metadata_bytes<=2*1024*1024 &&
        f.file_bytes<=8*1024*1024 && f.numeric_bytes<=64*1024,"cold row complete component bounded reservation");
    return f;
}
struct Receipt {
    std::uint64_t work=0,commits=0,staged=0,lookups=0,hits=0,misses=0,reads=0,read_bytes=0,writes=0,write_bytes=0,
        flushes=0,directory=0,visible=0,peak_pending=0,file_extent=0,exports=0,export_rows=0,peak_directory=0;
    [[nodiscard]] std::array<std::uint64_t,18> values() const {
        return {work,commits,staged,lookups,hits,misses,reads,read_bytes,writes,write_bytes,flushes,
            directory,visible,peak_pending,file_extent,exports,export_rows,peak_directory};
    }
};
#ifdef OPENPOKER_ROLE_COLD_APPEND_LOG
struct AppendReceipt {
    std::uint64_t read_seeks=0,write_seeks=0,committed_extent=0,live_bytes=0;
    [[nodiscard]] std::array<std::uint64_t,4> values() const {
        return {read_seeks,write_seeks,committed_extent,live_bytes};
    }
};
#endif
#ifdef OPENPOKER_ROLE_COLD_DURABLE_BATCH
// Caller must hold an exclusive generation lock and provide the digest from a
// separately trusted generation pointer. This primitive is not crash publication.
struct BatchEntry { Shape shape{}; std::uint64_t offset=0,size=0; bool present=false; };
static_assert(sizeof(BatchEntry)<=64,"cold batch modeled snapshot entry");
struct BatchReceipt {
    std::uint64_t reopen_hash_bytes=0,reopen_hash_entries=0,snapshot_hash_bytes=0,snapshot_hash_entries=0;
    std::uint64_t restored_entries=0,validated_live_records=0;
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
    std::uint64_t restored_census_work=0,restored_shape_visits=0;
#endif
#ifdef OPENPOKER_ROLE_COLD_SEQUENTIAL_REOPEN
    std::uint64_t sequential_bytes=0,sequential_reads=0,sequential_seeks=0;
    std::uint64_t sequential_live_bytes=0,sequential_sorted_entries=0,sequential_order_work=0;
#endif
};
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
// Logical Store-family census reconstructed without allocating a numerical row map.
struct ReopenCensus {
    std::size_t rows=0,slots=0,payload_bits=0,regret_cells=0,average_cells=0,policy_cells=0;
};
inline constexpr std::uint64_t reopen_census_row_work=2048,reopen_shape_work=128;
#ifdef OPENPOKER_ROLE_COLD_SEQUENTIAL_REOPEN
// Three stable byte passes sort bounded (<8 MiB) live offsets, using
// two pointer arrays and one 256-counter table. No numerical row map.
inline constexpr std::uint64_t sequential_sort_work(std::uint64_t live) {return 8192+128*live;}
inline constexpr std::uint64_t sequential_order_bytes(std::uint64_t live) {return 2176+16*live;}
#endif
inline std::size_t signed_regret_bits(const Record& record,std::size_t at) {
    std::array<std::uint64_t,6> limbs{};
    for(std::size_t i=0;i<limbs.size();++i)limbs[i]=word(record,at+8*i);
    if(limbs.back()>>63) {
        std::uint64_t carry=1;
        for(auto& limb:limbs) {
            limb=~limb;const auto before=limb;limb+=carry;
            carry=static_cast<std::uint64_t>(carry&&limb<before);
        }
    }
    for(std::size_t i=limbs.size();i>0;--i)
        if(limbs[i-1])return 64*(i-1)+std::bit_width(limbs[i-1]);
    return 0;
}
inline void accumulate_reopen_census(ReopenCensus& census,const Record& record,const Shape& shape) {
    const auto actions=static_cast<std::size_t>(shape.actions);
    std::size_t payload=2048+64*actions;
    bool regretted=false,averaged=false,nonuniform=false,positive=false;
    std::array<std::uint64_t,4> units{};std::array<bool,4> positive_regret{};
    std::uint64_t average_mass=0;
    const auto base=grid/actions,remainder=grid%actions;
    for(std::size_t i=0;i<actions;++i) {
        const auto at=descriptor_bytes+i*action_bytes;
        const auto regret_bits=signed_regret_bits(record,at);
        const auto avg=word(record,at+48);units[i]=word(record,at+56);
        positive_regret[i]=regret_bits!=0 && !(word(record,at+40)>>63);
        positive=positive||positive_regret[i];
        payload+=regret_bits+std::bit_width(avg);average_mass+=avg;
        regretted=regretted||regret_bits!=0;averaged=averaged||avg!=0;
        nonuniform=nonuniform||units[i]!=base+static_cast<std::uint64_t>(i<remainder);
    }
    require(average_mass%grid==0 && (positive || !nonuniform),
        "durable training restored average mass or neutral policy");
    if(positive)for(std::size_t i=0;i<actions;++i)
        require(positive_regret[i] || units[i]==0,"durable training restored policy support");
    ++census.rows;census.slots+=actions;census.payload_bits+=payload;
    if(regretted)census.regret_cells+=actions;
    if(averaged)census.average_cells+=actions;
    if(nonuniform)census.policy_cells+=actions;
}
#endif
struct BatchSnapshot {
    std::uint64_t absolute_end=0,extent=0,live_bytes=0,visible=0;
    std::vector<BatchEntry> entries;
};
using BatchDigest=std::array<std::uint64_t,8>;
struct BatchPlan {
    std::uint64_t absolute_start=0,epochs=0,visit_limit=0;
    bool operator==(const BatchPlan&) const=default;
    // Zero requests the complete per-batch product; any explicit smaller
    // bound is independent of persistent descriptor capacity.
};
class BatchHasher final {
    using W=role_ticket_stream::Word;
    role_ticket_stream::Words state_=role_ticket_stream::detail::iv;
    std::array<unsigned char,128> block_{};std::size_t used_=0;W total_=0;
    void compress(bool last) {
        role_ticket_stream::Block b{};
        for(std::size_t i=0;i<used_;++i)b[i/8]|=W(block_[i])<<(8*(i%8));
        total_+=used_;role_ticket_stream::detail::compress(state_,b,total_,last);
        block_.fill(0);used_=0;
    }
public:
    BatchHasher(){state_[0]^=0x01010040;}
    void add(std::span<const unsigned char> bytes) {
        for(auto b:bytes) {if(used_==128)compress(false);block_[used_++]=b;}
    }
    void word(W n){std::array<unsigned char,8> b{};for(unsigned i=0;i<8;++i)b[i]=static_cast<unsigned char>(n>>(8*i));add(b);}
    BatchDigest finish(){compress(true);return state_;}
};
#endif
class Owner final {
    struct Meta {
        std::uint64_t source=0,actions=0,slot=0;
        std::uint8_t bank=0,next_bank=0;
        bool present=false,pending=false,next_present=false;
#ifdef OPENPOKER_ROLE_COLD_APPEND_LOG
        // Only the current offset is readable. The next offset belongs to
        // an uncommitted immutable append; no bank rewrite is involved.
        std::uint64_t current_offset=0,next_offset=0;
#ifdef OPENPOKER_ROLE_COLD_COMPACT_APPEND
        std::uint16_t current_size=0,next_size=0;
#endif
#endif
    };
    static_assert(sizeof(Key)+sizeof(Meta)+64<=160,"cold row bounded modeled directory node");
    using Directory=std::map<Key,Meta>;
    Limits limits_;
    Forecast reservation_;
#ifdef OPENPOKER_ROLE_COLD_DURABLE_BATCH
    bool batch_mode_=false;
    BatchPlan batch_{};
    BatchReceipt batch_receipt_{};
    std::uint64_t prior_extent_=0,prior_visible_=0;
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
    ReopenCensus restored_census_{};
    bool restored_shapes_visited_=false;
#endif
    [[nodiscard]] std::uint64_t absolute_commits() const noexcept {return batch_mode_?batch_.absolute_start+receipt_.commits:receipt_.commits;}
    static Forecast batch_forecast(const Limits& l,const BatchPlan& b,std::uint64_t prior,
                                   std::uint64_t indexed,std::uint64_t live,bool fresh=false) {
        require(l.append_records && l.compact_append && b.epochs>0 && b.epochs<=32 &&
            b.epochs<=l.epochs && l.epochs<=max_epochs &&
            b.absolute_start<=63 && b.epochs<=63-b.absolute_start &&
            (!fresh || (!b.absolute_start && !prior && !indexed && !live)),
            "cold batch bounded absolute lifetime");
        require(l.directory_rows>0 && l.directory_rows<=max_directory_rows &&
            l.stage_rows>0 && l.stage_rows<=max_stage_rows && l.stage_rows<=l.directory_rows &&
            indexed<=l.directory_rows && live<=indexed &&
            (l.lookups_per_stage==1 || l.lookups_per_stage==2) &&
            (!l.export_mask || l.export_mask==(std::uint64_t{1}<<(b.epochs-1))),
            "cold batch independent directory and terminal export limits");
        require(l.holding_count==2
#ifdef OPENPOKER_ROLE_FULL52_UNIFORM
            || (l.holding_count==1326 && l.named_full52_uniform && l.lookups_per_stage==1 && l.shared_reads)
#endif
            ,"cold batch exact named holding contract");
#ifdef OPENPOKER_ROLE_FULL52_UNIFORM
        require(!l.named_full52_uniform || l.holding_count==1326,"cold batch uniform identity");
#endif
#ifdef OPENPOKER_ROLE_COLD_SHARED_READS
        require(!l.shared_reads || l.lookups_per_stage==1,"cold batch shared read lease");
#endif
        const auto product=b.epochs*l.stage_rows;
        const auto visits=b.visit_limit?b.visit_limit:product;
        require(visits>0 && visits<=product,"cold batch explicit cumulative visit limit");
#ifdef OPENPOKER_ROLE_COLD_BUDGET32
        require(!l.cumulative_stages || l.cumulative_stages==visits,"cold batch ambiguous cumulative visits");
#endif
        const auto index_upper=std::min(l.directory_rows,indexed+visits);
        const auto live_upper=std::min(index_upper,live+visits);
        Forecast f;
        f.metadata_bytes=160*l.directory_rows+16*l.stage_rows+4096+64*(indexed+index_upper);
        f.numeric_bytes+=8192;
        require(prior<=8*1024*1024 && visits*record_bytes<=8*1024*1024-prior,
            "cold batch total backing cap");
        f.file_bytes=prior+visits*record_bytes;
        f.lookup_calls=l.lookups_per_stage*visits;f.write_records=visits;
        f.export_calls=l.export_mask?1:0;f.export_rows=f.export_calls*live_upper;
        f.read_records=f.lookup_calls+f.export_rows;
#ifdef OPENPOKER_ROLE_COLD_SHARED_READS
        // H + R_end <= R_prior + L; prior live rows provide export credits.
        if(l.shared_reads)f.read_records=f.lookup_calls+f.export_calls*live;
#endif
        const auto m=map_work(l.directory_rows);
        f.work=512+1280*b.epochs+f.lookup_calls*(m+128)+visits*(m+1024+128)+
            (f.read_records+f.write_records)*record_work+f.export_calls*(256+128*index_upper);
        // Reopen has a known input extent and descriptor/live census. The next
        // candidate is bounded by independent cumulative staged visits. Meter
        // both hashes, map construction, live decoding and snapshot enumeration.
        if(!fresh)f.work+=16*prior+indexed*(512+m+128)+1024+live*record_work;
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
        if(!fresh)f.work+=live*reopen_census_row_work+indexed*reopen_shape_work;
#endif
#ifdef OPENPOKER_ROLE_COLD_SEQUENTIAL_REOPEN
        if(!fresh) {
            f.work+=sequential_sort_work(live);
            f.metadata_bytes+=sequential_order_bytes(live);
        }
#endif
        f.work+=16*f.file_bytes+640*index_upper+1024;
        require(f.work<=work_cap && f.metadata_bytes<=2*1024*1024 && f.numeric_bytes<=64*1024,
            "cold batch complete independent bounded reservation");
        return f;
    }
    static BatchHasher snapshot_hasher(const BatchSnapshot& snap) {
        BatchHasher h;const std::array<unsigned char,16> domain{'O','P','L','-','C','O','L','D','-','B','A','T','C','H','0','1'};h.add(domain);
        h.word(snap.absolute_end);h.word(snap.extent);h.word(snap.live_bytes);h.word(snap.visible);h.word(snap.entries.size());
        for(const auto& e:snap.entries){h.word(e.shape.actor);h.word(e.shape.holding);h.word(e.shape.ordinal);h.word(e.shape.source);
            h.word(e.shape.actions);h.word(e.offset);h.word(e.size);h.word(e.present?1:0);}
        return h;
    }
    BatchDigest digest_snapshot(const BatchSnapshot& snap) {
        auto h=snapshot_hasher(snap);
        require(std::filesystem::file_size(path_)==snap.extent && std::fseek(file_.get(),0,SEEK_SET)==0,"cold batch exact input extent");
        std::array<unsigned char,4096> buffer{};std::uint64_t left=snap.extent;
        while(left){const auto n=static_cast<std::size_t>(std::min<std::uint64_t>(left,buffer.size()));
            require(std::fread(buffer.data(),1,n,file_.get())==n,"cold batch prefix short read");h.add(std::span(buffer).first(n));left-=n;}
        return h.finish();
    }
#ifdef OPENPOKER_ROLE_COLD_SEQUENTIAL_REOPEN
    void validate_sequential_snapshot(const BatchSnapshot& snap,const BatchDigest& trusted,
                                      std::vector<const BatchEntry*>& ordered) {
        static_assert(sizeof(const BatchEntry*)<=8 && sizeof(std::size_t)<=8);
        require(ordered.size()==snap.visible,"cold sequential exact live offset census");
        const auto sort_work=sequential_sort_work(snap.visible);
        charge(sort_work);
        batch_receipt_.sequential_order_work=sort_work;
        batch_receipt_.sequential_sorted_entries=ordered.size();
        std::vector<const BatchEntry*> scratch(ordered.size());
        for(unsigned shift=0;shift<24;shift+=8) {
            std::array<std::size_t,256> positions{};
            for(const auto* entry:ordered) {
                require(entry->offset < (std::uint64_t{1}<<23),"cold sequential bounded offset");
                ++positions[(entry->offset>>shift)&255];
            }
            std::size_t at=0;
            for(auto& count:positions) {
                const auto previous=count;
                count=at;
                at+=previous;
            }
            require(at==ordered.size(),"cold sequential exact radix census");
            for(const auto* entry:ordered)scratch[positions[(entry->offset>>shift)&255]++]=entry;
            ordered.swap(scratch);
        }
        // Reject overlapping live extents before reading numerical data.
        std::uint64_t previous_end=0;
        for(const auto* entry:ordered) {
            require(entry->offset>=previous_end && entry->offset<=snap.extent &&
                entry->size<=snap.extent-entry->offset,"cold sequential overlapping live extent");
            previous_end=entry->offset+entry->size;
        }
        auto hasher=snapshot_hasher(snap);
        require(std::filesystem::file_size(path_)==snap.extent && std::fseek(file_.get(),0,SEEK_SET)==0,
            "cold batch exact input extent");
        ++batch_receipt_.sequential_seeks;
        std::array<unsigned char,4096> gap_buffer{};
        std::uint64_t cursor=0;
        auto read_and_hash=[&](std::span<unsigned char> bytes) {
            require(!bytes.empty() && bytes.size()<=snap.extent-cursor &&
                std::fread(bytes.data(),1,bytes.size(),file_.get())==bytes.size(),
                "cold batch prefix short read");
            hasher.add(bytes);
            cursor+=bytes.size();
            batch_receipt_.sequential_bytes+=bytes.size();
            ++batch_receipt_.sequential_reads;
        };
        auto advance=[&](std::uint64_t end) {
            require(end>=cursor && end<=snap.extent,"cold sequential monotone prefix");
            while(cursor<end) {
                const auto n=static_cast<std::size_t>(std::min<std::uint64_t>(end-cursor,gap_buffer.size()));
                read_and_hash(std::span(gap_buffer).first(n));
            }
        };
        for(const auto* entry:ordered) {
            advance(entry->offset);
            Record raw{};
            read_and_hash(std::span(raw).first(static_cast<std::size_t>(entry->size)));
            batch_receipt_.sequential_live_bytes+=entry->size;
            charge(record_work);
            ++batch_receipt_.validated_live_records;
            compact::unpack(raw,static_cast<std::size_t>(entry->size));
            validate_record(raw,entry->shape,batch_.absolute_start,limits_.holding_count);
            charge(reopen_census_row_work);
            batch_receipt_.restored_census_work+=reopen_census_row_work;
            accumulate_reopen_census(restored_census_,raw,entry->shape);
        }
        advance(snap.extent);
        require(hasher.finish()==trusted,"cold batch trusted digest mismatch");
        require(cursor==snap.extent && batch_receipt_.sequential_live_bytes==snap.live_bytes &&
            batch_receipt_.validated_live_records==snap.visible,"cold sequential complete authenticated live prefix");
    }
#endif
    void charge_digest(const BatchSnapshot& snap,bool reopen) {
        charge(16*snap.extent+512*snap.entries.size()+1024);
        if(reopen){batch_receipt_.reopen_hash_bytes+=snap.extent;batch_receipt_.reopen_hash_entries+=snap.entries.size();}
        else {batch_receipt_.snapshot_hash_bytes+=snap.extent;batch_receipt_.snapshot_hash_entries+=snap.entries.size();}
    }
#else
    [[nodiscard]] std::uint64_t absolute_commits() const noexcept {return receipt_.commits;}
#endif
    Receipt receipt_{};
    std::filesystem::path path_;
    BufferedFile file_;
    Directory directory_;
    std::vector<Directory::iterator> pending_;
    bool active_=false,visiting_=false,failed_=false,closed_=false;
    std::uint64_t last_export_=0,epoch_lookups_=0;
#ifdef OPENPOKER_ROLE_COLD_APPEND_LOG
    AppendReceipt append_{};
    bool append_positioned_=false;
#if defined(OPENPOKER_ROLE_COLD_COMPACT_APPEND) && defined(OPENPOKER_ROLE_COLD_ROWS_TEST_HOOK)
    std::size_t short_pending_write_=0;
#endif
#endif

    void charge(std::uint64_t n) {
        require(n<=reservation_.work-receipt_.work,"cold row component work exhausted");receipt_.work+=n;
    }
    void healthy() const {require(!failed_&&!closed_,"cold row owner failed or closed");}
    void match(const Meta& m,const Shape& s) const {
        require(m.source==s.source && m.actions==s.actions,"cold row changed immutable descriptor");
    }
    std::uint64_t offset(const Meta& m,std::uint8_t bank) const {
        require(m.slot<limits_.directory_rows && bank<2,"cold row bank address");
        const auto at=(2*m.slot+bank)*record_bytes;
        require(at<=reservation_.file_bytes-record_bytes &&
            at<=static_cast<std::uint64_t>(std::numeric_limits<long>::max()),"cold row physical extent");
        return at;
    }
    Record read(const Shape& s,const Meta& m) {
        require(receipt_.reads<reservation_.read_records,"cold row read record cap");
        charge(record_work);
#ifdef OPENPOKER_ROLE_COLD_COMPACT_APPEND
        const auto bytes=limits_.compact_append?m.current_size:record_bytes;
#else
        constexpr auto bytes=record_bytes;
#endif
#ifdef OPENPOKER_ROLE_COLD_APPEND_LOG
        const auto at=limits_.append_records?m.current_offset:offset(m,m.bank);
        if(limits_.append_records) {
#ifdef OPENPOKER_ROLE_COLD_COMPACT_APPEND
            const bool layout=limits_.compact_append?
                bytes>=compact::minimum && bytes<=compact::maximum:at%record_bytes==0;
#else
            const bool layout=at%record_bytes==0;
#endif
            require(m.present && layout && at<=append_.committed_extent &&
                bytes<=append_.committed_extent-at,"cold append committed offset outside published extent");
        }
#else
        const auto at=offset(m,m.bank);
#endif
        require(at<=receipt_.file_extent && bytes<=receipt_.file_extent-at,
            "cold row committed record outside written extent");
        Record r{};
        {
#ifdef OPENPOKER_ROLE_COLD_KERNEL_PROFILE
            const phase::Measure timer(phase::Phase::read_io);
#endif
#ifdef OPENPOKER_ROLE_COLD_APPEND_LOG
            if(limits_.append_records) {
                append_positioned_=false;
                require(std::fseek(file_.get(),static_cast<long>(at),SEEK_SET)==0,"cold append committed seek");
                ++append_.read_seeks;
                require(std::fread(r.data(),1,bytes,file_.get())==bytes,"cold row short committed read");
            }else
#endif
            {
                require(std::fseek(file_.get(),static_cast<long>(at),SEEK_SET)==0 &&
                    std::fread(r.data(),1,r.size(),file_.get())==r.size(),"cold row short committed read");
            }
        }
        ++receipt_.reads;receipt_.read_bytes+=bytes;
#ifdef OPENPOKER_ROLE_COLD_COMPACT_APPEND
        if(limits_.compact_append)compact::unpack(r,bytes);
#endif
        validate_record(r,s,absolute_commits(),limits_.holding_count);
        return r;
    }
    void write(const Meta& m,const Record& r) {
        require(receipt_.writes<reservation_.write_records,"cold row write record cap");charge(record_work);
#ifdef OPENPOKER_ROLE_COLD_COMPACT_APPEND
        const auto bytes=limits_.compact_append?m.next_size:record_bytes;
#else
        constexpr auto bytes=record_bytes;
#endif
#ifdef OPENPOKER_ROLE_COLD_APPEND_LOG
        const auto at=limits_.append_records?m.next_offset:offset(m,m.next_bank);
        if(limits_.append_records) {
#ifdef OPENPOKER_ROLE_COLD_COMPACT_APPEND
            const bool layout=limits_.compact_append?
                bytes>=compact::minimum && bytes<=compact::maximum:at%record_bytes==0;
#else
            const bool layout=at%record_bytes==0;
#endif
            require(at==receipt_.file_extent && layout && at<=reservation_.file_bytes &&
                bytes<=reservation_.file_bytes-at && at<=static_cast<std::uint64_t>(std::numeric_limits<long>::max()),
                "cold append bounded monotone write");
        }
#else
        const auto at=offset(m,m.next_bank);
#endif
        {
#ifdef OPENPOKER_ROLE_COLD_KERNEL_PROFILE
            const phase::Measure timer(phase::Phase::write_io);
#endif
#ifdef OPENPOKER_ROLE_COLD_APPEND_LOG
            if(limits_.append_records) {
                // A seek is mandatory after a read or a new epoch, but a
                // consecutive append can reuse the write-mode stdio cursor.
                if(!append_positioned_) {
                    require(std::fseek(file_.get(),static_cast<long>(at),SEEK_SET)==0,"cold append pending seek");
                    ++append_.write_seeks;append_positioned_=true;
                }
#if defined(OPENPOKER_ROLE_COLD_COMPACT_APPEND) && defined(OPENPOKER_ROLE_COLD_ROWS_TEST_HOOK)
                if(short_pending_write_) {
                    const auto count=std::exchange(short_pending_write_,0);
                    require(count<bytes && std::fwrite(r.data(),1,count,file_.get())==count &&
                        std::fflush(file_.get())==0,"cold compact control could not write partial frame");
                    throw std::runtime_error("cold compact short pending write control");
                }
#endif
                require(std::fwrite(r.data(),1,bytes,file_.get())==bytes,"cold row short pending write");
            }else
#endif
            {
                require(std::fseek(file_.get(),static_cast<long>(at),SEEK_SET)==0 &&
                    std::fwrite(r.data(),1,r.size(),file_.get())==r.size(),"cold row short pending write");
            }
        }
        ++receipt_.writes;receipt_.write_bytes+=bytes;
        receipt_.file_extent=std::max(receipt_.file_extent,at+bytes);
    }
public:
    Owner(const std::filesystem::path& path,Limits limits={}):
        limits_(limits),reservation_(forecast(limits)),path_(path),file_(path,true,true) {
        pending_.reserve(static_cast<std::size_t>(limits.stage_rows));charge(512);
    }
#ifdef OPENPOKER_ROLE_COLD_DURABLE_BATCH
    // Reopen only an exact trusted generation; no truncation or fallback.
    Owner(const std::filesystem::path& path,Limits limits,BatchPlan plan,const BatchSnapshot& snap,const BatchDigest& trusted)
        :limits_(limits),reservation_(batch_forecast(limits,plan,snap.extent,snap.entries.size(),snap.visible)),batch_mode_(true),batch_(plan),
         prior_extent_(snap.extent),prior_visible_(snap.visible),path_(path),file_(path,false,true,true) {
        require(snap.absolute_end==plan.absolute_start && snap.entries.size()<=limits.directory_rows &&
            snap.visible<=snap.entries.size() && snap.live_bytes<=snap.extent,"cold batch snapshot bounds/start");
        pending_.reserve(static_cast<std::size_t>(limits.stage_rows));charge(512);charge_digest(snap,true);
#ifdef OPENPOKER_ROLE_COLD_SEQUENTIAL_REOPEN
        std::vector<const BatchEntry*> ordered;
        ordered.reserve(static_cast<std::size_t>(snap.visible));
#else
        require(digest_snapshot(snap)==trusted,"cold batch trusted digest mismatch");
#endif
        std::optional<Key> previous;std::uint64_t live=0,visible=0;
        for(const auto& entry:snap.entries) {
            charge(map_work(limits_.directory_rows)+128);++batch_receipt_.restored_entries;
            validate_shape(entry.shape,limits.holding_count);const auto k=key(entry.shape);
            require(!previous || *previous<k,"cold batch sorted unique descriptors");previous=k;
            Meta m{entry.shape.source,entry.shape.actions,static_cast<std::uint64_t>(directory_.size())};
            m.present=entry.present;m.current_offset=entry.offset;m.current_size=static_cast<std::uint16_t>(entry.size);
            if(entry.present) {
                require(entry.size>=compact::minimum && entry.size<=compact::maximum && entry.offset<=snap.extent &&
                    entry.size<=snap.extent-entry.offset,"cold batch record offset/size");
                require(visible<snap.visible,"cold batch live validation quota");
#ifdef OPENPOKER_ROLE_COLD_SEQUENTIAL_REOPEN
                ordered.push_back(&entry);
#else
                charge(record_work);++batch_receipt_.validated_live_records;
                Record raw{};require(std::fseek(file_.get(),static_cast<long>(entry.offset),SEEK_SET)==0 &&
                    std::fread(raw.data(),1,static_cast<std::size_t>(entry.size),file_.get())==entry.size,"cold batch live record read");
                compact::unpack(raw,static_cast<std::size_t>(entry.size));
                validate_record(raw,entry.shape,plan.absolute_start,limits.holding_count);
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
                charge(reopen_census_row_work);batch_receipt_.restored_census_work+=reopen_census_row_work;
                accumulate_reopen_census(restored_census_,raw,entry.shape);
#endif
#endif
                live+=entry.size;++visible;
            } else require(!entry.offset && !entry.size,"cold batch absent descriptor offset");
            require(directory_.emplace(k,m).second,"cold batch duplicate descriptor");
        }
        require(live==snap.live_bytes && visible==snap.visible,"cold batch exact live census");
#ifdef OPENPOKER_ROLE_COLD_SEQUENTIAL_REOPEN
        validate_sequential_snapshot(snap,trusted,ordered);
#endif
        receipt_.directory=directory_.size();receipt_.peak_directory=receipt_.directory;
        receipt_.visible=visible;receipt_.file_extent=snap.extent;
        append_.committed_extent=snap.extent;append_.live_bytes=live;
    }
    // Snapshot is a candidate. Caller publishes its digest and generation only
    // under its external lock/atomic protocol after this owner is closed.
    std::pair<BatchSnapshot,BatchDigest> close_batch() {
        try {
            healthy();require(batch_mode_ && !active_ && !visiting_ && pending_.empty() && receipt_.commits>0 &&
                receipt_.commits==batch_.epochs && receipt_.exports==reservation_.export_calls,"cold batch close phase");
            require(std::fflush(file_.get())==0 && receipt_.file_extent==append_.committed_extent,
                "cold batch close committed extent");
            BatchSnapshot snap{absolute_commits(),append_.committed_extent,append_.live_bytes,receipt_.visible,{}};
            charge(128*directory_.size());snap.entries.reserve(directory_.size());
            for(const auto& [k,m]:directory_)snap.entries.push_back({{k.actor,k.holding,k.ordinal,m.source,m.actions},
                m.present?m.current_offset:0,m.present?static_cast<std::uint64_t>(m.current_size):std::uint64_t{0},m.present});
            charge_digest(snap,false);const auto digest=digest_snapshot(snap);file_.close();closed_=true;
            return {std::move(snap),digest};
        }catch(...){failed_=true;throw;}
    }
    // Fresh batch has the same bounded receipt and snapshot accounting.
    Owner(const std::filesystem::path& path,Limits limits,BatchPlan plan)
        :limits_(limits),reservation_(batch_forecast(limits,plan,0,0,0,true)),batch_mode_(true),batch_(plan),path_(path),file_(path,true,true) {
        require(plan.absolute_start==0,"cold fresh batch absolute start");
        pending_.reserve(static_cast<std::size_t>(limits.stage_rows));charge(512);
    }
#endif
    Owner(const Owner&)=delete;Owner& operator=(const Owner&)=delete;
    [[nodiscard]] const Receipt& receipt() const noexcept{return receipt_;}
#ifdef OPENPOKER_ROLE_COLD_DURABLE_BATCH
    [[nodiscard]] const BatchReceipt& batch_receipt() const noexcept{return batch_receipt_;}
    [[nodiscard]] bool batch_mode() const noexcept{return batch_mode_;}
    [[nodiscard]] const BatchPlan& admitted_batch_plan() const noexcept{return batch_;}
    static Forecast forecast_batch(const Limits& limits,const BatchPlan& plan,std::uint64_t prior_extent,
                                   std::uint64_t prior_indexed,std::uint64_t prior_live,bool fresh) {
        return batch_forecast(limits,plan,prior_extent,prior_indexed,prior_live,fresh);
    }
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
    [[nodiscard]] const ReopenCensus& restored_census() const noexcept{return restored_census_;}
    [[nodiscard]] bool restored_shapes_visited() const noexcept{return restored_shapes_visited_;}
    template<class Callback> void visit_restored_shapes(Callback&& callback) {
        try {
            healthy();require(batch_mode_ && !restored_shapes_visited_ && !active_ && !visiting_ &&
                pending_.empty() && receipt_.commits==0,"durable training restored descriptor visit phase");
            visiting_=true;
            for(const auto& [k,m]:directory_) {
                charge(reopen_shape_work);
                const Shape shape{k.actor,k.holding,k.ordinal,m.source,m.actions};
                callback(shape);++batch_receipt_.restored_shape_visits;
            }
            require(batch_receipt_.restored_shape_visits==receipt_.directory,
                "durable training complete restored descriptor census");
            restored_shapes_visited_=true;visiting_=false;
        }catch(...){visiting_=false;failed_=true;throw;}
    }
#endif
#endif
#ifdef OPENPOKER_ROLE_COLD_APPEND_LOG
    [[nodiscard]] const AppendReceipt& append_receipt() const {
        require(limits_.append_records,"cold append receipt requires append owner");return append_;
    }
#endif
    [[nodiscard]] const Forecast& reservation() const noexcept{return reservation_;}
    [[nodiscard]] const Limits& admitted_limits() const noexcept{return limits_;}
    [[nodiscard]] bool failed() const noexcept{return failed_;}
    void begin(std::uint64_t epoch) {
        try {healthy();require(!active_&&!visiting_&&pending_.empty()&&epoch==absolute_commits()+1&&epoch<=
#ifdef OPENPOKER_ROLE_COLD_DURABLE_BATCH
                (batch_mode_?batch_.absolute_start+batch_.epochs:limits_.epochs)
#else
                limits_.epochs
#endif
#ifdef OPENPOKER_ROLE_COLD_DURABLE_BATCH
                &&(!batch_mode_ || receipt_.commits<batch_.epochs)
#endif
                ,"cold row epoch begin order");
            charge(256);epoch_lookups_=0;active_=true;
#ifdef OPENPOKER_ROLE_COLD_APPEND_LOG
            if(limits_.append_records) {
                require(append_.committed_extent==receipt_.file_extent,"cold append begin extent");
                append_positioned_=false;
            }
#endif
        }catch(...){failed_=true;throw;}
    }
    std::optional<Record> lookup(const Shape& s) {
        try {healthy();require(active_&&!visiting_&&epoch_lookups_<limits_.lookups_per_stage*limits_.stage_rows&&receipt_.lookups<reservation_.lookup_calls,
                "cold row lookup outside active or bounded lease");
            validate_shape(s,limits_.holding_count);charge(map_work(limits_.directory_rows)+128);
            ++epoch_lookups_;++receipt_.lookups;
            auto found=directory_.find(key(s));
            if(found==directory_.end()){++receipt_.misses;return std::nullopt;}
            const auto& m=found->second;match(m,s);
            if(!m.present){++receipt_.misses;return std::nullopt;}
            ++receipt_.hits;return read(s,m);
        }catch(...){failed_=true;throw;}
    }
#ifdef OPENPOKER_ROLE_COLD_COMPACT_APPEND
    void stage(const Shape& s,std::optional<Record> next) {
#else
    void stage(const Shape& s,const std::optional<Record>& next) {
#endif
        try {healthy();require(active_&&!visiting_&&pending_.size()<limits_.stage_rows&&receipt_.staged<reservation_.write_records,
                "cold row staging cap or phase");
            validate_shape(s,limits_.holding_count);charge(map_work(limits_.directory_rows)+1024);
            if(next)validate_record(*next,s,absolute_commits()+1,limits_.holding_count);
            auto it=directory_.find(key(s));
            if(it==directory_.end()) {
                require(directory_.size()<limits_.directory_rows,"cold row directory cap before allocation");
                auto [entry,inserted]=directory_.emplace(key(s),
                    Meta{s.source,s.actions,static_cast<std::uint64_t>(directory_.size())});
                require(inserted,"cold row directory insert");it=entry;
                receipt_.directory=directory_.size();receipt_.peak_directory=std::max(receipt_.peak_directory,receipt_.directory);
            }
            auto& m=it->second;match(m,s);
            require(!m.pending,"cold row duplicate pending stage");
            m.next_bank=static_cast<std::uint8_t>(1-m.bank);m.next_present=next.has_value();
#ifdef OPENPOKER_ROLE_COLD_APPEND_LOG
            if(limits_.append_records)m.next_offset=next?receipt_.file_extent:0;
#endif
#ifdef OPENPOKER_ROLE_COLD_COMPACT_APPEND
            if(limits_.compact_append)m.next_size=next?static_cast<std::uint16_t>(compact::pack(*next,s.actions)):0;
#endif
            if(next)write(m,*next);
            m.pending=true;pending_.push_back(it);++receipt_.staged;
            receipt_.peak_pending=std::max(receipt_.peak_pending,static_cast<std::uint64_t>(pending_.size()));
        }catch(...){failed_=true;throw;}
    }
    void commit(std::optional<std::uint64_t> expected_visible=std::nullopt) {
        try {healthy();require(active_&&!visiting_&&!pending_.empty()&&receipt_.commits<limits_.epochs
#ifdef OPENPOKER_ROLE_COLD_DURABLE_BATCH
                &&(!batch_mode_ || receipt_.commits<batch_.epochs)
#endif
                ,"cold row commit outside active epoch");
            charge(1024+128*pending_.size());
            auto projected=receipt_.visible;
#ifdef OPENPOKER_ROLE_COLD_COMPACT_APPEND
            auto next_extent=append_.committed_extent;
            auto projected_bytes=append_.live_bytes;
#endif
            for(const auto it:pending_) {
                const auto& m=it->second;require(m.pending && m.next_bank!=m.bank,"cold row pending publication identity");
#ifdef OPENPOKER_ROLE_COLD_APPEND_LOG
#ifdef OPENPOKER_ROLE_COLD_COMPACT_APPEND
                if(limits_.compact_append) {
                    require(m.current_size<=projected_bytes &&
                        (m.present?(m.current_size>=compact::minimum && m.current_size<=compact::maximum &&
                            m.current_offset<=append_.committed_extent &&
                            m.current_size<=append_.committed_extent-m.current_offset):m.current_size==0),
                        "cold compact prior publication extent");
                    projected_bytes-=m.current_size;
                    if(m.next_present) {
                        require(m.next_offset==next_extent && m.next_size>=compact::minimum &&
                            m.next_size<=compact::maximum && next_extent<=receipt_.file_extent &&
                            m.next_size<=receipt_.file_extent-next_extent,"cold compact pending contiguous extent");
                        next_extent+=m.next_size;
                        projected_bytes+=m.next_size;
                    } else require(!m.next_offset && !m.next_size,"cold compact absent pending extent");
                } else
#endif
                if(limits_.append_records && m.next_present)require(m.next_offset>=append_.committed_extent &&
                    m.next_offset%record_bytes==0 && m.next_offset<=receipt_.file_extent &&
                    record_bytes<=receipt_.file_extent-m.next_offset,"cold append pending publication offset");
#endif
                if(m.present&&!m.next_present)--projected;
                else if(!m.present&&m.next_present)++projected;
            }
            require(!expected_visible || *expected_visible==projected,"cold row projected publication census");
#ifdef OPENPOKER_ROLE_COLD_SHARED_READS
            if(limits_.shared_reads)require(receipt_.hits<=receipt_.lookups &&
                projected<=receipt_.lookups-receipt_.hits
#ifdef OPENPOKER_ROLE_COLD_DURABLE_BATCH
                    +(batch_mode_?prior_visible_:0)
#endif
                ,
                "cold shared read publication exceeds lookup credits");
#endif
#ifdef OPENPOKER_ROLE_COLD_APPEND_LOG
#ifdef OPENPOKER_ROLE_COLD_COMPACT_APPEND
            if(limits_.compact_append)require(next_extent==receipt_.file_extent &&
                receipt_.file_extent==receipt_.write_bytes
#ifdef OPENPOKER_ROLE_COLD_DURABLE_BATCH
                    +(batch_mode_?prior_extent_:0)
#endif
                    && projected_bytes<=receipt_.file_extent &&
                projected*compact::minimum<=projected_bytes && projected_bytes<=projected*compact::maximum,
                "cold compact projected byte census");
            else
#endif
            if(limits_.append_records)require(receipt_.file_extent==receipt_.writes*record_bytes &&
                projected*record_bytes<=receipt_.file_extent,"cold append projected byte census");
#endif
            {
#ifdef OPENPOKER_ROLE_COLD_KERNEL_PROFILE
                const phase::Measure timer(phase::Phase::flush);
#endif
                require(std::fflush(file_.get())==0 && std::filesystem::file_size(path_)==receipt_.file_extent,
                    "cold row pending flush or extent");
            }
            ++receipt_.flushes;
            // No allocations, callbacks or I/O from here until every row's
            // bank selector is published. Old images were never overwritten.
            for(const auto it:pending_) {
                auto& m=it->second;
#ifdef OPENPOKER_ROLE_COLD_APPEND_LOG
                if(limits_.append_records)m.current_offset=m.next_present?m.next_offset:0;
#ifdef OPENPOKER_ROLE_COLD_COMPACT_APPEND
                if(limits_.compact_append)m.current_size=m.next_size;
#endif
#endif
                m.present=m.next_present;m.bank=m.next_bank;m.pending=false;
            }
#ifdef OPENPOKER_ROLE_COLD_APPEND_LOG
            if(limits_.append_records) {
                append_.committed_extent=receipt_.file_extent;
#ifdef OPENPOKER_ROLE_COLD_COMPACT_APPEND
                append_.live_bytes=limits_.compact_append?projected_bytes:projected*record_bytes;
#else
                append_.live_bytes=projected*record_bytes;
#endif
                append_positioned_=false;
            }
#endif
            receipt_.visible=projected;pending_.clear();++receipt_.commits;active_=false;
        }catch(...){failed_=true;throw;}
    }
#ifdef OPENPOKER_ROLE_COLD_ROWS_TEST_HOOK
#ifdef OPENPOKER_ROLE_COLD_COMPACT_APPEND
    void short_next_append_for_control(std::size_t bytes) {
        healthy();
        require(limits_.compact_append && active_ && !visiting_ && !short_pending_write_ &&
            bytes>0 && bytes<compact::minimum,"cold compact short pending control phase");
        short_pending_write_=bytes;
    }
#endif
    // Only the closed synthetic probe can deliberately damage its own file.
    // Preserve the published logical extent, so the next exact native read
    // encounters a genuine short backing-file read and fails closed.
    void truncate_owned_file_for_control(std::uint64_t extent) {
        healthy();
        require(!active_&&!visiting_&&receipt_.commits>0&&extent<receipt_.file_extent&&
                std::fflush(file_.get())==0,"cold row synthetic truncation preconditions");
#ifdef _WIN32
        require(_chsize_s(_fileno(file_.get()),extent)==0,"cold row synthetic truncation");
#else
        require(::ftruncate(::fileno(file_.get()),static_cast<off_t>(extent))==0,"cold row synthetic truncation");
#endif
        require(std::filesystem::file_size(path_)==extent,"cold row synthetic actual file extent");
    }
#endif
    void finish() {
        try {healthy();require(!active_&&!visiting_&&pending_.empty()&&receipt_.commits==limits_.epochs&&
                receipt_.exports==reservation_.export_calls
#ifdef OPENPOKER_ROLE_COLD_DURABLE_BATCH
                && !batch_mode_
#endif
                ,"cold row incomplete owner close");
            file_.close();closed_=true;
        }catch(...){failed_=true;throw;}
    }
    template<class Callback> void visit_committed(Callback&& callback) {
        try {healthy();require(!active_&&!visiting_&&absolute_commits()>0&&absolute_commits()!=last_export_&&
                (limits_.export_mask&(std::uint64_t{1}<<(
#ifdef OPENPOKER_ROLE_COLD_DURABLE_BATCH
                    batch_mode_?receipt_.commits-1:
#endif
                    absolute_commits()-1)))&&receipt_.exports<reservation_.export_calls,
                "cold row export outside explicit schedule");
#ifdef OPENPOKER_ROLE_COLD_SHARED_READS
            if(limits_.shared_reads)require(receipt_.reads==receipt_.hits &&
                receipt_.hits<=receipt_.lookups && receipt_.visible<=receipt_.lookups-receipt_.hits
#ifdef OPENPOKER_ROLE_COLD_DURABLE_BATCH
                    +(batch_mode_?prior_visible_:0)
#endif
                    &&
                receipt_.reads<=reservation_.read_records &&
                receipt_.visible<=reservation_.read_records-receipt_.reads,
                "cold shared terminal read reservation");
#endif
            charge(256+128*directory_.size());visiting_=true;
            std::uint64_t count=0;
            for(const auto& [k,m]:directory_) if(m.present) {
                require(receipt_.export_rows<reservation_.export_rows,"cold row export row cap");
                const Shape s{k.actor,k.holding,k.ordinal,m.source,m.actions};
                const auto record=read(s,m);
                callback(record);++receipt_.export_rows;++count;
            }
            require(count==receipt_.visible,"cold row complete ordered export census");
            ++receipt_.exports;last_export_=absolute_commits();visiting_=false;
        }catch(...){failed_=true;visiting_=false;throw;}
    }
};
} // namespace openpoker::virtual_role_cold_rows
