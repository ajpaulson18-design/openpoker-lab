#pragma once
// Bounded read-only authenticated page-index primitive. The external caller
// must supply a trusted generation identity from a previously audited
// publisher. Selective authentication is not a full backing audit.
#if !defined(OPENPOKER_ROLE_COLD_DURABLE_BATCH) || !defined(OPENPOKER_ROLE_COLD_COMPACT_APPEND)
#error "authenticated page reader requires the existing compact durable record contract"
#endif
#include "virtual_role_cold_rows.hpp"
#include <algorithm>
#include <array>
#include <bit>
#include <cstddef>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <limits>
#include <optional>
#include <span>
#include <string>
#include <string_view>
#include <utility>

namespace openpoker::virtual_role_authenticated_pages {
namespace cold=virtual_role_cold_rows;
using Word=std::uint64_t;
using Bytes=std::span<const unsigned char>;
using Hash=std::array<unsigned char,32>;
using Aggregate=std::array<Word,8>;
inline constexpr std::size_t page_cap=4096,header=104,leaf_bytes=128,ref_bytes=112;
inline constexpr std::size_t leaf_max=30,branch_max=32,cache_pages=8;
inline constexpr std::size_t filter_bits=8192,filter_bytes=1024,generation_bytes=8+16+ref_bytes+filter_bytes;
inline constexpr Word index_cap=1600,backing_cap=8*1024*1024,query_cap=400;
inline constexpr std::string_view page_domain="OPL-ROLE-PAGE-V1",row_domain="OPL-ROLE-PAGE-ROW-V1",
    generation_domain="OPL-ROLE-PAGE-GENERATION-V1",membership_domain="OPL-PAGE-NEGATIVE-V1";
inline constexpr Hash zero_hash{};
inline void require(bool condition,const char* message) {if(!condition)throw std::runtime_error(message);}
inline Word word(Bytes raw,std::size_t offset) {
    require(offset<=raw.size() && 8<=raw.size()-offset,"page reader bounded word");
    Word value=0;
    for(std::size_t i=0;i<8;++i)value|=Word(raw[offset+i])<<(8*i);
    return value;
}
inline bool magic(Bytes raw,std::string_view expected) {
    return raw.size()>=expected.size() && std::equal(expected.begin(),expected.end(),raw.begin(),
        [](char a,unsigned char b){return static_cast<unsigned char>(a)==b;});
}
inline Hash hash(Bytes raw,std::string_view domain) {
    cold::BatchHasher owner;
    for(char ch:domain) {
        const std::array<unsigned char,1> one{static_cast<unsigned char>(ch)};
        owner.add(one);
    }
    owner.add(raw);
    const auto full=owner.finish();
    Hash result{};
    for(std::size_t i=0;i<result.size();++i)result[i]=static_cast<unsigned char>(full[i/8]>>(8*(i%8)));
    return result;
}
inline Hash read_hash(Bytes raw,std::size_t offset) {
    require(offset<=raw.size() && 32<=raw.size()-offset,"page reader bounded digest");
    Hash h{};std::copy_n(raw.begin()+static_cast<std::ptrdiff_t>(offset),h.size(),h.begin());return h;
}
inline std::string hex(const Hash& value) {
    static constexpr char digits[]="0123456789abcdef";
    std::string result;result.reserve(64);
    for(auto b:value){result.push_back(digits[b>>4]);result.push_back(digits[b&15]);}
    return result;
}
inline void valid_aggregate(const Aggregate& a) {
    const auto index=a[0],live=a[1],slots=a[2],payload=a[3],extent=a[7];
    require(index>0 && index<=index_cap && live<=index && 2*live<=slots && slots<=4*live &&
        a[4]<=slots && a[5]<=slots && a[6]<=slots && 49*live<=extent && extent<=289*live &&
        2048*live+64*slots<=payload && payload<=4096*live,"page reader bounded authenticated aggregate shape");
}
inline Aggregate add(Aggregate a,const Aggregate& b) {
    for(std::size_t i=0;i<a.size();++i) {
        require(b[i]<=std::numeric_limits<Word>::max()-a[i],"page reader aggregate overflow");a[i]+=b[i];
    }
    return a;
}
struct Ref {
    Hash digest{};Word lo=0,hi=0;Aggregate aggregate{};
    bool operator==(const Ref&) const=default;
};
inline Ref read_ref(Bytes raw,std::size_t at) {
    require(at<=raw.size() && ref_bytes<=raw.size()-at,"page reader bounded child reference");
    Ref r{read_hash(raw,at),word(raw,at+32),word(raw,at+40),{}};
    for(std::size_t i=0;i<r.aggregate.size();++i)r.aggregate[i]=word(raw,at+48+8*i);
    require(r.digest!=zero_hash && r.lo<=r.hi && r.hi<(Word{1}<<56),"page reader authenticated child range");
    valid_aggregate(r.aggregate);return r;
}
inline std::array<unsigned,2> holding_cards(Word holding) {
    require(holding<1326,"page reader physical holding extent");
    for(unsigned first=0;first<51;++first) {
        const auto count=static_cast<Word>(51-first);
        if(holding<count)return {first,static_cast<unsigned>(first+1+holding)};
        holding-=count;
    }
    throw std::runtime_error("page reader holding unrank exhausted");
}
// Validate exact scalar visible observation and a common suit representative.
// Catalog/History source occurrence authorization belongs to the solver owner.
inline void valid_visible(Word actor,Word holding,Word ordinal) {
    require(actor<2 && holding<1326 && (ordinal>>33)<1105,"page reader visible scalar identity");
    const auto length=static_cast<unsigned>((ordinal>>30)&7);
    require(length==0 || length==3 || length==4 || length==5,"page reader visible board depth");
    const auto mask=(Word{1}<<(6*length))-1;
    require((ordinal&((Word{1}<<30)-1)&~mask)==0,"page reader unused visible board bits");
    const auto own=holding_cards(holding);
    std::array<unsigned,5> board{};
    std::array<bool,52> used{};
    used[own[0]]=true;used[own[1]]=true;
    for(unsigned i=0;i<length;++i) {
        const auto card=static_cast<unsigned>((ordinal>>(6*i))&63);
        require(card<52 && !used[card],"page reader visible physical blocker legality");
        used[card]=true;board[i]=card;
        if(i>0 && i<3)require(board[i-1]<board[i],"page reader canonical unordered flop");
    }
    std::array<unsigned,4> suit{0,1,2,3};
    do {
        auto image_card=[&](unsigned c){return 4*(c/4)+suit[c%4];};
        std::array<unsigned,2> hand{image_card(own[0]),image_card(own[1])};
        if(hand[1]<hand[0])std::swap(hand[1],hand[0]);
        std::array<unsigned,5> image{};
        for(unsigned i=0;i<length;++i)image[i]=image_card(board[i]);
        if(length>=3)std::sort(image.begin(),image.begin()+3);
        require(!(hand<own || (hand==own && image<board)),"page reader canonical common suit orbit");
    }while(std::next_permutation(suit.begin(),suit.end()));
}
inline Word key(const cold::Shape& shape) {
    valid_visible(shape.actor,shape.holding,shape.ordinal);
    cold::validate_shape(shape,1326);
    return (shape.actor<<55)|(shape.holding<<44)|shape.ordinal;
}
inline void valid_key(Word packed) {
    require(packed<(Word{1}<<56),"page reader packed key extent");
    valid_visible(packed>>55,(packed>>44)&2047,packed&((Word{1}<<44)-1));
}
struct Entry {
    cold::Shape shape{};Word offset=0,size=0,present=0;
    Hash record{};Word payload=0,regret_cells=0,average_cells=0,policy_cells=0;
    Word packed=0;
    std::array<unsigned char,leaf_bytes> wire{};
    [[nodiscard]] Aggregate aggregate() const {
        return {1,present,present*shape.actions,payload,regret_cells,average_cells,policy_cells,size};
    }
};
inline Entry read_entry(Bytes raw,std::size_t at) {
    require(at<=raw.size() && leaf_bytes<=raw.size()-at,"page reader bounded leaf item");
    Entry e{};
    e.shape={word(raw,at),word(raw,at+8),word(raw,at+16),word(raw,at+24),word(raw,at+32)};
    e.offset=word(raw,at+40);e.size=word(raw,at+48);e.present=word(raw,at+56);
    e.record=read_hash(raw,at+64);
    e.payload=word(raw,at+96);e.regret_cells=word(raw,at+104);
    e.average_cells=word(raw,at+112);e.policy_cells=word(raw,at+120);
    e.packed=virtual_role_authenticated_pages::key(e.shape);
    require(e.present<=1,"page reader exact descriptor presence bit");
    const auto k=e.shape.actions;
    if(e.present) {
        require(e.size>=49 && e.size<=289 && e.offset<=backing_cap && e.size<=backing_cap-e.offset &&
            e.record!=zero_hash && (e.regret_cells==0 || e.regret_cells==k) &&
            (e.average_cells==0 || e.average_cells==k) && (e.policy_cells==0 || e.policy_cells==k) &&
            (e.regret_cells || e.average_cells) && e.payload>=2048+64*k && e.payload<=4096,
            "page reader valid live descriptor and family census");
    } else require(!e.offset && !e.size && !e.payload && !e.regret_cells && !e.average_cells &&
        !e.policy_cells && e.record==zero_hash,"page reader exact absent descriptor");
    std::copy_n(raw.begin()+static_cast<std::ptrdiff_t>(at),leaf_bytes,e.wire.begin());
    return e;
}
struct Page {
    std::array<unsigned char,page_cap> raw{};
    std::size_t size=0;
    Ref ref{};
    std::size_t count=0;
    bool leaf=false;
    [[nodiscard]] Bytes bytes() const {return std::span(raw).first(size);}
};
inline void validate_page(Page& page,const Ref& reference) {
    const auto raw=page.bytes();
    require(raw.size()>header && raw.size()<=page_cap && magic(raw,"OPLMPI01") &&
        hash(raw,page_domain)==reference.digest,"page reader authenticated immutable page bytes");
    const auto kind=word(raw,8),count=word(raw,16);
    require(kind<=1 && count>0 && count<=(kind?branch_max:leaf_max) &&
        raw.size()==header+count*(kind?ref_bytes:leaf_bytes),
        "page reader exact bounded page extent");
    Aggregate sum{},claimed{};
    for(std::size_t i=0;i<claimed.size();++i)claimed[i]=word(raw,40+8*i);
    require(word(raw,24)==reference.lo && word(raw,32)==reference.hi && claimed==reference.aggregate,
        "page reader trusted page range and aggregate");
    Word first=0,last=0;
    for(std::size_t i=0;i<count;++i) {
        Word lo=0,hi=0;Aggregate a{};
        if(kind==0) {
            const auto e=read_entry(raw,header+i*leaf_bytes);
            lo=hi=e.packed;a=e.aggregate();
        } else {
            const auto r=read_ref(raw,header+i*ref_bytes);
            lo=r.lo;hi=r.hi;a=r.aggregate;
        }
        require(i==0 || last<lo,"page reader strictly sorted disjoint page entries");
        if(!i)first=lo;
        last=hi;sum=add(sum,a);
    }
    require(first==reference.lo && last==reference.hi && sum==reference.aggregate,
        "page reader exact canonical page aggregate");
    page.ref=reference;page.leaf=kind==0;page.count=static_cast<std::size_t>(count);
}
template<std::size_t N>
std::size_t read_file(const std::filesystem::path& path,std::array<unsigned char,N>& dest,std::size_t minimum) {
    require(std::filesystem::is_regular_file(path) && !std::filesystem::is_symlink(path),
        "page reader regular nonsymlink artifact");
    const auto extent=std::filesystem::file_size(path);
    require(extent>=minimum && extent<=N,"page reader bounded artifact extent");
    std::ifstream in(path,std::ios::binary);
    require(bool(in),"page reader artifact open");
    in.read(reinterpret_cast<char*>(dest.data()),static_cast<std::streamsize>(extent));
    require(in.gcount()==static_cast<std::streamsize>(extent) && in.peek()==std::char_traits<char>::eof(),
        "page reader exact artifact read");
    return static_cast<std::size_t>(extent);
}
struct Generation {
    Word epoch=0,extent=0;Ref root{};
    std::array<unsigned char,filter_bytes> filter{};
};
inline Generation parse_generation(Bytes raw,const Hash& trusted,Word epoch) {
    require(raw.size()==generation_bytes && magic(raw,"OPLMPG01") && hash(raw,generation_domain)==trusted,
        "page reader authenticated generation frame");
    Generation g{};g.epoch=word(raw,8);g.extent=word(raw,16);
    require(g.epoch==epoch && epoch>=32 && epoch<=48 && g.extent>0 && g.extent<=backing_cap,
        "page reader named generation epoch and extent");
    g.root=read_ref(raw,24);
    require(g.root.aggregate[7]<=g.extent,"page reader live bytes within trusted extent");
    std::copy_n(raw.begin()+24+ref_bytes,filter_bytes,g.filter.begin());
    return g;
}
inline bool maybe_contains(const Generation& g,Word packed) {
    std::array<unsigned char,8> raw{};
    for(std::size_t i=0;i<8;++i)raw[i]=static_cast<unsigned char>(packed>>(8*i));
    const auto h=hash(raw,membership_domain);
    for(std::size_t i=0;i<8;i+=2) {
        const auto bit=(std::size_t(h[i])|(std::size_t(h[i+1])<<8))%filter_bits;
        if(!(g.filter[bit/8]&(1U<<(bit%8))))return false;
    }
    return true;
}
inline std::size_t regret_bits(const cold::Record& row,std::size_t at) {
    std::array<Word,6> limbs{};
    for(std::size_t i=0;i<limbs.size();++i)limbs[i]=cold::word(row,at+8*i);
    if(limbs.back()>>63) {
        Word carry=1;
        for(auto& lane:limbs){lane=~lane;const auto old=lane;lane+=carry;carry=static_cast<Word>(carry && lane<old);}
    }
    for(std::size_t i=limbs.size();i>0;--i)if(limbs[i-1])
        return 64*(i-1)+static_cast<std::size_t>(std::bit_width(limbs[i-1]));
    return 0;
}
struct Receipt {
    Word generation_reads=0,generation_bytes_read=0,page_misses=0,page_bytes=0,page_hits=0,peak_cache=0;
    Word lookup_queries=0,negative_skips=0,false_positives=0,record_reads=0,record_bytes=0,max_depth=0;
    [[nodiscard]] std::array<Word,12> values() const {
        return {generation_reads,generation_bytes_read,page_misses,page_bytes,page_hits,peak_cache,
            lookup_queries,negative_skips,false_positives,record_reads,record_bytes,max_depth};
    }
};
struct Result {
    std::optional<Entry> entry;
    std::array<unsigned char,289> record{};
    std::size_t size=0;
};

class Reader final {
    struct Slot {Page page{};Word age=0;bool used=false;};
    std::filesystem::path directory_;
    std::ifstream backing_;
    Word physical_extent_=0,clock_=0;
    std::array<Slot,cache_pages> cache_{};
    Receipt receipt_{};
    std::optional<Generation> generation_;
    const Page& open(const Ref& ref) {
        ++clock_;
        for(auto& slot:cache_)if(slot.used && slot.page.ref.digest==ref.digest) {
            require(slot.page.ref==ref,"page reader exact cached authenticated reference");
            ++receipt_.page_hits;slot.age=clock_;return slot.page;
        }
        Slot* selected=nullptr;
        for(auto& slot:cache_)if(!slot.used){selected=&slot;break;}
        if(!selected)selected=&*std::min_element(cache_.begin(),cache_.end(),[](const Slot& a,const Slot& b){return a.age<b.age;});
        // A failed read or authentication must not leave an old trusted Ref
        // associated with partially replaced raw cache bytes.
        selected->used=false;
        selected->page.size=read_file(directory_/"pages"/(hex(ref.digest)+".bin"),selected->page.raw,header+1);
        validate_page(selected->page,ref);
        selected->used=true;selected->age=clock_;
        ++receipt_.page_misses;receipt_.page_bytes+=selected->page.size;
        Word used=0;for(const auto& s:cache_)used+=static_cast<Word>(s.used);
        receipt_.peak_cache=std::max(receipt_.peak_cache,used);
        return selected->page;
    }
    std::optional<Entry> find(Word packed) {
        auto ref=generation_->root;
        for(Word depth=1;depth<=16;++depth) {
            receipt_.max_depth=std::max(receipt_.max_depth,depth);
            const auto& page=open(ref);
            const auto raw=page.bytes();
            std::size_t lo=0,hi=page.count;
            if(page.leaf) {
                auto leaf_key=[&](std::size_t i) {
                    const auto at=header+i*leaf_bytes;
                    return (word(raw,at)<<55)|(word(raw,at+8)<<44)|word(raw,at+16);
                };
                // Full canonicality was checked when this immutable page
                // entered the cache; search only its ordered scalar keys.
                while(lo<hi) {
                    const auto mid=lo+(hi-lo)/2;
                    if(leaf_key(mid)<packed)lo=mid+1;else hi=mid;
                }
                if(lo<page.count && leaf_key(lo)==packed)return read_entry(raw,header+lo*leaf_bytes);
                return std::nullopt;
            }
            while(lo<hi) {
                const auto mid=lo+(hi-lo)/2;
                if(word(raw,header+mid*ref_bytes+40)<packed)lo=mid+1;else hi=mid;
            }
            // Copy the selected reference before the next cache lookup.
            ref=read_ref(raw,header+std::min(lo,page.count-1)*ref_bytes);
        }
        throw std::runtime_error("page reader bounded lookup depth exceeded");
    }
    void read_record(Result& result) {
        const auto& e=*result.entry;
        if(!e.present)return;
        require(e.offset<=generation_->extent && e.size<=generation_->extent-e.offset,
            "page reader accessed row outside trusted generation extent");
        backing_.clear();backing_.seekg(static_cast<std::streamoff>(e.offset));
        require(bool(backing_),"page reader exact row seek");
        result.size=static_cast<std::size_t>(e.size);
        backing_.read(reinterpret_cast<char*>(result.record.data()),static_cast<std::streamsize>(result.size));
        require(backing_.gcount()==static_cast<std::streamsize>(result.size),"page reader exact compact record read");
        ++receipt_.record_reads;receipt_.record_bytes+=result.size;
        auto bytes=std::span(result.record).first(result.size);
        require(hash(bytes,row_domain)==e.record,"page reader authenticated accessed live record");
        cold::Record raw{};std::copy(bytes.begin(),bytes.end(),raw.begin());
        cold::compact::unpack(raw,result.size);
        cold::validate_record(raw,e.shape,generation_->epoch,1326);
        Word payload=2048+64*e.shape.actions;
        bool r=false,a=false,p=false;
        for(std::size_t i=0;i<e.shape.actions;++i) {
            const auto at=cold::descriptor_bytes+i*cold::action_bytes;
            const auto rb=regret_bits(raw,at);
            const auto avg=cold::word(raw,at+48),policy=cold::word(raw,at+56);
            payload+=rb+static_cast<std::size_t>(std::bit_width(avg));
            r=r||rb;a=a||avg;p=p||policy!=cold::compact::share(e.shape.actions,i);
        }
        require(payload==e.payload && e.regret_cells==e.shape.actions*static_cast<Word>(r) &&
            e.average_cells==e.shape.actions*static_cast<Word>(a) &&
            e.policy_cells==e.shape.actions*static_cast<Word>(p),
            "page reader exact accessed numeric payload and family census");
        const auto extent=cold::compact::pack(raw,static_cast<std::size_t>(e.shape.actions));
        require(extent==result.size && std::equal(bytes.begin(),bytes.end(),raw.begin()),
            "page reader exact compact record canonical roundtrip");
    }
public:
    explicit Reader(const std::filesystem::path& dir):directory_(dir) {
        require(std::filesystem::is_directory(dir) && !std::filesystem::is_symlink(dir) &&
            std::filesystem::is_directory(dir/"pages") && !std::filesystem::is_symlink(dir/"pages"),
            "page reader exact artifact directories");
        const auto path=dir/"rows48.bin";
        require(std::filesystem::is_regular_file(path) && !std::filesystem::is_symlink(path),
            "page reader regular backing artifact");
        physical_extent_=std::filesystem::file_size(path);
        require(physical_extent_>0 && physical_extent_<=backing_cap,"page reader bounded backing extent");
        backing_.open(path,std::ios::binary);require(bool(backing_),"page reader backing open");
    }
    void set_generation(Word epoch,const Hash& trusted) {
        require(!generation_ || epoch>generation_->epoch,"page reader increasing generation epoch");
        std::array<unsigned char,generation_bytes> raw{};
        const auto n=read_file(directory_/("generation"+std::to_string(epoch)+".bin"),raw,generation_bytes);
        auto next=parse_generation(std::span(raw).first(n),trusted,epoch);
        require(next.extent<=physical_extent_ && (!generation_ || next.extent>=generation_->extent),
            "page reader trusted generation backing extent");
        open(next.root);
        generation_=next;
        ++receipt_.generation_reads;receipt_.generation_bytes_read+=n;
    }
    [[nodiscard]] const Generation& generation() const {
        require(generation_.has_value(),"page reader generation not authenticated");
        return *generation_;
    }
    Result lookup(Word packed,bool filter) {
        require(generation_.has_value() && receipt_.lookup_queries<query_cap,"page reader bounded lookup request");
        valid_key(packed);++receipt_.lookup_queries;
        Result result{};
        if(filter && !maybe_contains(*generation_,packed)) {++receipt_.negative_skips;return result;}
        result.entry=find(packed);
        if(filter && !result.entry)++receipt_.false_positives;
        if(result.entry)read_record(result);
        return result;
    }
    [[nodiscard]] const Receipt& receipt() const noexcept {return receipt_;}
};
static_assert(sizeof(Page)<=page_cap+256);
static_assert(sizeof(Reader)<=48*1024,"page reader fixed bounded resident metadata");
}
