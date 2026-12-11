#pragma once
// Named prospective V2 packed page-log wire and isolated prefix/suffix streams.
// No exclusive writer, publication, current-pointer or crash-recovery claim.
#include "virtual_role_authenticated_page_cow.hpp"

namespace openpoker::virtual_role_addressed_page_log {
namespace p=virtual_role_authenticated_pages;
namespace cow=virtual_role_authenticated_page_cow;
using p::Word;using p::Hash;using p::Aggregate;using p::Bytes;using p::Entry;using p::require;
inline constexpr std::size_t ref_bytes=120,frame_bytes=360;
inline constexpr Word page_log_cap=8*1024*1024,row_log_cap=p::backing_cap;
inline constexpr Word address_limit=Word{1}<<52;
inline constexpr std::string_view page_domain="OPL-ROLE-PACKED-PAGE-V2",
    frame_domain="OPL-ROLE-PACKED-GENERATION-V2",
    page_delta_domain="OPL-ROLE-PACKED-PAGE-DELTA-V2",
    row_delta_domain="OPL-ROLE-PACKED-ROW-DELTA-V2";
inline Word address(Word offset,Word size) {
    require(offset<address_limit && size>p::header && size<=p::page_cap && size<=address_limit-offset,
        "addressed page exact offset/size field");
    return (offset<<12)|(size-1);
}
struct Ref {
    p::Ref base{};Word where=0;
    [[nodiscard]] Word offset() const{return where>>12;}
    [[nodiscard]] Word size() const{return (where&4095)+1;}
    [[nodiscard]] bool operator==(const Ref&) const=default;
    void check() const {
        require(base.digest!=p::zero_hash && base.lo<=base.hi && base.hi<(Word{1}<<56) &&
            address(offset(),size())==where,"addressed page exact reference");
        p::valid_aggregate(base.aggregate);
    }
    void within(Word extent) const {
        check();require(offset()<=extent && size()<=extent-offset(),
            "addressed page reference outside trusted page extent");
    }
};
inline Ref read_ref(Bytes raw,std::size_t at) {
    require(at<=raw.size() && ref_bytes<=raw.size()-at,"addressed page exact complete reference");
    Ref result{p::read_ref(raw,at),p::word(raw,at+112)};result.check();return result;
}
inline void set_ref(std::span<unsigned char> raw,std::size_t at,const Ref& ref) {
    ref.check();cow::set_ref(raw,at,ref.base);cow::set_word(raw,at+112,ref.where);
}
using Identity=std::array<unsigned char,96>;
struct Generation {
    Word epoch=0,rows=0,pages=0,prior_rows=0,prior_pages=0;
    Identity identity{};
    Hash prior_mark{},row_mark{},page_mark{};
    Ref root{};
    [[nodiscard]] bool operator==(const Generation&) const=default;
    void check() const {
        require(epoch>=32 && epoch<=48 && prior_rows<=rows && rows<=row_log_cap &&
            prior_pages<=pages && pages<=page_log_cap && row_mark!=p::zero_hash && page_mark!=p::zero_hash &&
            (epoch==32?(prior_mark==p::zero_hash && !prior_rows && !prior_pages):
                        (prior_mark!=p::zero_hash && prior_rows>0 && prior_pages>0)),
            "addressed page exact generation identity/extent chain shape");
        root.within(pages);
        require(root.base.aggregate[7]<=rows,"addressed page live census within trusted row extent");
    }
};
inline std::array<unsigned char,frame_bytes> frame_wire(const Generation& g) {
    g.check();std::array<unsigned char,frame_bytes> raw{};
    cow::set_magic(raw,0,"OPLMAG02");
    const std::array<Word,5> values{g.epoch,g.rows,g.pages,g.prior_rows,g.prior_pages};
    for(std::size_t i=0;i<values.size();++i)cow::set_word(raw,8+8*i,values[i]);
    cow::set_bytes(raw,48,g.identity);cow::set_bytes(raw,144,g.prior_mark);cow::set_bytes(raw,176,g.row_mark);
    cow::set_bytes(raw,208,g.page_mark);set_ref(raw,240,g.root);
    return raw;
}
inline Generation parse_frame(Bytes raw,const Hash& trust,const Identity& identity,Word epoch,
                              Word actual_rows,Word actual_pages) {
    require(raw.size()==frame_bytes && p::magic(raw,"OPLMAG02") && p::hash(raw,frame_domain)==trust,
        "addressed page exact externally authenticated generation");
    Generation g{};
    g.epoch=p::word(raw,8);g.rows=p::word(raw,16);g.pages=p::word(raw,24);
    g.prior_rows=p::word(raw,32);g.prior_pages=p::word(raw,40);
    std::copy_n(raw.begin()+48,96,g.identity.begin());
    g.prior_mark=p::read_hash(raw,144);g.row_mark=p::read_hash(raw,176);g.page_mark=p::read_hash(raw,208);
    g.root=read_ref(raw,240);g.check();
    require(g.identity==identity && g.epoch==epoch && g.rows<=actual_rows && g.pages<=actual_pages,
        "addressed page exact expected game/profile/seed, epoch and available prefix");
    const auto encoded=frame_wire(g);
    require(std::equal(raw.begin(),raw.end(),encoded.begin()),"addressed page canonical generation wire");
    return g;
}
struct Page {
    std::array<unsigned char,p::page_cap> raw{};
    std::size_t size=0,count=0;
    Ref ref{};bool leaf=false;
    Word max_row_end=0;
    [[nodiscard]] Bytes bytes() const {return std::span(raw).first(size);}
};
namespace detail {
inline void inspect_page(Page& page,const Ref& ref,Word row_extent,const Hash& hash) {
    ref.check();
    const auto raw=page.bytes();
    require(raw.size()==ref.size() && p::magic(raw,"OPLMPI02") && hash==ref.base.digest,
        "addressed page exact bytes at authenticated physical address");
    const auto kind=p::word(raw,8),count=p::word(raw,16);
    require(kind<=1 && count>0 && count<=(kind?p::branch_max:p::leaf_max) &&
        raw.size()==p::header+count*(kind?ref_bytes:p::leaf_bytes),
        "addressed page exact bounded node extent");
    Aggregate total{},claimed{};
    for(std::size_t i=0;i<claimed.size();++i)claimed[i]=p::word(raw,40+8*i);
    require(p::word(raw,24)==ref.base.lo && p::word(raw,32)==ref.base.hi && claimed==ref.base.aggregate,
        "addressed page exact authenticated range and aggregate");
    Word first=0,last=0,row_max=0;
    std::array<std::pair<Word,Word>,p::branch_max> physical{};
    for(std::size_t i=0;i<count;++i) {
        Word lo=0,hi=0;Aggregate aggregate{};
        if(!kind) {
            const auto e=p::read_entry(raw,p::header+i*p::leaf_bytes);
            lo=hi=e.packed;aggregate=e.aggregate();
            require(e.offset<=row_extent && e.size<=row_extent-e.offset,
                "addressed page leaf record outside trusted row extent");
            row_max=std::max(row_max,e.offset+e.size);
        } else {
            const auto child=read_ref(raw,p::header+i*ref_bytes);child.within(ref.offset());
            lo=child.base.lo;hi=child.base.hi;aggregate=child.base.aggregate;
            physical[i]={child.offset(),child.offset()+child.size()};
        }
        require(i==0 || last<lo,"addressed page strictly disjoint ordered child keys");
        if(i==0)first=lo;
        last=hi;total=p::add(total,aggregate);
    }
    if(kind) {
        std::sort(physical.begin(),physical.begin()+static_cast<std::ptrdiff_t>(count));
        for(std::size_t i=1;i<count;++i)require(physical[i-1].second<=physical[i].first,
            "addressed page disjoint direct child physical extents");
    }
    require(first==ref.base.lo && last==ref.base.hi && total==ref.base.aggregate,
        "addressed page exact canonical complete node");
    page.ref=ref;page.leaf=kind==0;page.count=static_cast<std::size_t>(count);page.max_row_end=row_max;
}
} // namespace detail

inline void validate_page(Page& page,const Ref& ref,Word row_extent) {
    detail::inspect_page(page,ref,row_extent,p::hash(page.bytes(),page_domain));
}

class DeltaHash final {
    p::cold::BatchHasher hasher_;
public:
    explicit DeltaHash(std::string_view domain) {
        for(char c:domain){const std::array<unsigned char,1> one{static_cast<unsigned char>(c)};hasher_.add(one);}
    }
    void add(Bytes raw){hasher_.add(raw);}
    Hash finish() {
        const auto full=hasher_.finish();
        Hash out{};
        for(std::size_t i=0;i<out.size();++i)out[i]=static_cast<unsigned char>(full[i/8]>>(8*(i%8)));
        return out;
    }
};
// Isolated prospective owner: original prefix stream is read-only and the
// new suffix file is opened once. Absolute logical offsets select the proper
// stream with no content-digest pathname lookup or descriptor-size map.
// Nonempty frames/records may not straddle the immutable prefix boundary.
class PrefixSuffix final {
    std::ifstream prefix_;
    std::fstream suffix_;
    Word prefix_size_=0,suffix_size_=0,cap_=0;
    Word opens_=0,prefix_reads_=0,suffix_reads_=0,append_calls_=0;
public:
    PrefixSuffix(const std::filesystem::path& prefix,const std::filesystem::path& suffix,Word cap):cap_(cap) {
        require(std::filesystem::is_regular_file(prefix) && !std::filesystem::is_symlink(prefix) &&
            !std::filesystem::exists(suffix) && !std::filesystem::is_symlink(suffix),
            "addressed page isolated immutable prefix and fresh suffix");
        prefix_size_=std::filesystem::file_size(prefix);
        require(prefix_size_>0 && prefix_size_<=cap_,"addressed page bounded immutable prefix extent");
        prefix_.open(prefix,std::ios::binary);
        require(bool(prefix_),"addressed page exact immutable prefix stream open");++opens_;
        suffix_.open(suffix,std::ios::binary|std::ios::in|std::ios::out|std::ios::trunc);
        require(bool(suffix_),"addressed page exact isolated suffix stream open");++opens_;
    }
    [[nodiscard]] Word prefix_size() const noexcept{return prefix_size_;}
    [[nodiscard]] Word extent() const noexcept{return prefix_size_+suffix_size_;}
    [[nodiscard]] Word opens() const noexcept{return opens_;}
    [[nodiscard]] Word prefix_reads() const noexcept{return prefix_reads_;}
    [[nodiscard]] Word suffix_reads() const noexcept{return suffix_reads_;}
    [[nodiscard]] Word append_calls() const noexcept{return append_calls_;}
    void read(Word offset,std::span<unsigned char> raw,Word trusted_extent) {
        require(!raw.empty() && trusted_extent<=extent() && offset<=trusted_extent && raw.size()<=trusted_extent-offset,
            "addressed page exact physical read within trusted extent");
        std::istream* stream=nullptr;
        Word local=0;
        if(offset<prefix_size_) {
            require(raw.size()<=prefix_size_-offset,"addressed page read crosses immutable prefix boundary");
            stream=&prefix_;local=offset;
        } else {
            suffix_.flush();require(bool(suffix_),"addressed page flush isolated candidate suffix");
            stream=&suffix_;local=offset-prefix_size_;
        }
        stream->clear();stream->seekg(static_cast<std::streamoff>(local));
        require(bool(*stream),"addressed page exact physical seek");
        stream->read(reinterpret_cast<char*>(raw.data()),static_cast<std::streamsize>(raw.size()));
        require(stream->gcount()==static_cast<std::streamsize>(raw.size()),"addressed page exact physical read");
        if(offset<prefix_size_)++prefix_reads_;else ++suffix_reads_;
    }
    Word append(Bytes raw) {
        require(raw.size()<=cap_-extent(),"addressed page bounded physical append");
        const auto offset=extent();
        if(raw.empty())return offset;
        suffix_.clear();suffix_.seekp(static_cast<std::streamoff>(suffix_size_));
        require(bool(suffix_),"addressed page exact suffix append seek");
        suffix_.write(reinterpret_cast<const char*>(raw.data()),static_cast<std::streamsize>(raw.size()));
        require(bool(suffix_),"addressed page exact suffix append write");
        suffix_size_+=raw.size();++append_calls_;return offset;
    }
    void flush() {
        suffix_.flush();require(bool(suffix_),"addressed page exact isolated suffix flush");
    }
};
static_assert(sizeof(Page)<=p::page_cap+256);


struct Receipt {
    Word page_reads=0,page_bytes=0,page_hits=0,peak_cache=0,page_writes=0,page_write_bytes=0,dedup_pages=0;
    Word record_reads=0,record_bytes=0,lookup_queries=0,max_lookup_depth=0,epochs=0,changes=0,
        appended_records=0,row_append_bytes=0,max_update_depth=0,peak_merged_leaf=0,peak_merged_branch=0;
    Word page_stream_opens=0,row_stream_opens=0,page_prefix_reads=0,page_suffix_reads=0,
        row_prefix_reads=0,row_suffix_reads=0,row_segment_writes=0,frame_read_calls=0,frame_write_calls=0;
    [[nodiscard]] std::array<Word,27> values() const {
        return {page_reads,page_bytes,page_hits,peak_cache,page_writes,page_write_bytes,dedup_pages,
            record_reads,record_bytes,lookup_queries,max_lookup_depth,epochs,changes,appended_records,row_append_bytes,
            max_update_depth,peak_merged_leaf,peak_merged_branch,page_stream_opens,row_stream_opens,
            page_prefix_reads,page_suffix_reads,row_prefix_reads,row_suffix_reads,row_segment_writes,frame_read_calls,frame_write_calls};
    }
};
struct Result {
    std::optional<Entry> entry;
    std::array<unsigned char,289> record{};
    std::size_t size=0;
};

enum class FrameStorage { separate_files, packed_suffix };

class Owner final {
    struct Slot {Page page{};Word age=0;bool used=false;};
    std::filesystem::path staging_;
    std::optional<PrefixSuffix> pages_,rows_;
    std::optional<std::ofstream> frames_;
    std::array<Slot,p::cache_pages> cache_{};
    Word clock_=0;
    Generation generation_{};
    Receipt receipt_{};

    const Page& open(const Ref& ref) {
        ref.within(generation_.pages);
        ++clock_;
        for(auto& slot:cache_)if(slot.used && slot.page.ref.where==ref.where) {
            require(slot.page.ref==ref && slot.page.max_row_end<=generation_.rows,
                "addressed page exact cached physical identity and row extent");
            ++receipt_.page_hits;slot.age=clock_;return slot.page;
        }
        Slot* selected=nullptr;
        for(auto& slot:cache_)if(!slot.used){selected=&slot;break;}
        if(!selected)selected=&*std::min_element(cache_.begin(),cache_.end(),[](const Slot& a,const Slot& b){return a.age<b.age;});
        selected->used=false;
        selected->page.size=static_cast<std::size_t>(ref.size());
        pages_->read(ref.offset(),std::span(selected->page.raw).first(selected->page.size),generation_.pages);
        validate_page(selected->page,ref,generation_.rows);
        selected->used=true;selected->age=clock_;
        ++receipt_.page_reads;receipt_.page_bytes+=selected->page.size;
        receipt_.page_prefix_reads=pages_->prefix_reads();receipt_.page_suffix_reads=pages_->suffix_reads();
        Word used=0;for(const auto& slot:cache_)used+=static_cast<Word>(slot.used);
        receipt_.peak_cache=std::max(receipt_.peak_cache,used);
        return selected->page;
    }
    Ref put(Page page,Ref ref,Word row_extent,DeltaHash& delta,const Page* old) {
        ref.base.digest=p::hash(page.bytes(),page_domain);
        ref.where=address(pages_->extent(),page.size);
        // Validate the candidate with the exact next physical address and
        // row extent before appending, reusing the digest from these same bytes.
        // Already-authenticated previous bytes permit exact local identity reuse.
        detail::inspect_page(page,ref,row_extent,ref.base.digest);
        if(old && old->size==page.size && std::equal(page.bytes().begin(),page.bytes().end(),old->raw.begin())) {
            require(old->ref.base==ref.base && old->ref.size()==page.size,
                "addressed page exact local prior dedup identity");
            ++receipt_.dedup_pages;return old->ref;
        }
        const auto offset=pages_->append(page.bytes());
        require(offset==ref.offset(),"addressed page exact appended physical address");
        delta.add(page.bytes());++receipt_.page_writes;receipt_.page_write_bytes+=page.size;
        return ref;
    }
    static void head(Page& page,bool leaf,std::size_t count,const Ref& ref) {
        cow::set_magic(page.raw,0,"OPLMPI02");cow::set_word(page.raw,8,leaf?0:1);cow::set_word(page.raw,16,count);
        cow::set_word(page.raw,24,ref.base.lo);cow::set_word(page.raw,32,ref.base.hi);
        for(std::size_t i=0;i<ref.base.aggregate.size();++i)cow::set_word(page.raw,40+8*i,ref.base.aggregate[i]);
        page.size=p::header+count*(leaf?p::leaf_bytes:ref_bytes);
    }
    Ref put_leaf(std::span<const Entry> entries,Word row_extent,DeltaHash& delta,const Page* old) {
        require(!entries.empty() && entries.size()<=p::leaf_max,"addressed page bounded leaf group");
        Page page{};Ref ref{};
        ref.base.lo=entries.front().packed;ref.base.hi=entries.back().packed;
        for(const auto& e:entries)ref.base.aggregate=p::add(ref.base.aggregate,e.aggregate());
        p::valid_aggregate(ref.base.aggregate);head(page,true,entries.size(),ref);
        for(std::size_t i=0;i<entries.size();++i)cow::set_bytes(page.raw,p::header+i*p::leaf_bytes,entries[i].wire);
        return put(std::move(page),ref,row_extent,delta,old);
    }
    Ref put_branch(std::span<const Ref> children,Word row_extent,DeltaHash& delta,const Page* old) {
        require(!children.empty() && children.size()<=p::branch_max,"addressed page bounded branch group");
        Page page{};Ref ref{};
        ref.base.lo=children.front().base.lo;ref.base.hi=children.back().base.hi;
        for(const auto& child:children)ref.base.aggregate=p::add(ref.base.aggregate,child.base.aggregate);
        p::valid_aggregate(ref.base.aggregate);head(page,false,children.size(),ref);
        for(std::size_t i=0;i<children.size();++i)set_ref(page.raw,p::header+i*ref_bytes,children[i]);
        return put(std::move(page),ref,row_extent,delta,old);
    }
    template<class T,class F>
    static std::vector<Ref> partition(std::span<const T> items,std::size_t cap,const Page* old,F emit) {
        require(!items.empty(),"addressed page nonempty balanced partition");
        const auto count=(items.size()+cap-1)/cap,base=items.size()/count,extra=items.size()%count;
        std::vector<Ref> result;result.reserve(count);
        std::size_t at=0;
        for(std::size_t i=0;i<count;++i) {
            const auto size=base+static_cast<std::size_t>(i<extra);
            result.push_back(emit(items.subspan(at,size),count==1?old:nullptr));at+=size;
        }
        require(at==items.size(),"addressed page exact balanced partition extent");
        return result;
    }
    std::vector<Ref> visit(const Ref& ref,std::span<const Entry> updates,Word next_row_extent,DeltaHash& delta,unsigned depth) {
        require(depth<=cow::depth_cap && !updates.empty() && updates.size()<=cow::changes_cap,"addressed page bounded COW update depth");
        receipt_.max_update_depth=std::max(receipt_.max_update_depth,Word(depth));
        const auto page=open(ref);const auto raw=page.bytes();
        if(page.leaf) {
            std::vector<Entry> merged;merged.reserve(page.count+updates.size());
            std::size_t at=0;
            for(std::size_t i=0;i<page.count;++i) {
                auto prior=p::read_entry(raw,p::header+i*p::leaf_bytes);
                while(at<updates.size() && updates[at].packed<prior.packed)merged.push_back(updates[at++]);
                if(at<updates.size() && updates[at].packed==prior.packed) {
                    require(updates[at].shape==prior.shape,"addressed page immutable descriptor shape");
                    merged.push_back(updates[at++]);
                } else merged.push_back(std::move(prior));
            }
            while(at<updates.size())merged.push_back(updates[at++]);
            require(merged.size()<=cow::merged_leaf_cap,"addressed page bounded merged leaf scratch");
            receipt_.peak_merged_leaf=std::max(receipt_.peak_merged_leaf,Word(merged.size()));
            return partition<Entry>(merged,p::leaf_max,&page,[&](auto chunk,const Page* old){
                return put_leaf(chunk,next_row_extent,delta,old);});
        }
        std::vector<Ref> merged;merged.reserve(page.count+updates.size());
        std::size_t at=0;
        for(std::size_t i=0;i<page.count;++i) {
            const auto child=read_ref(raw,p::header+i*ref_bytes);
            std::size_t end=at;
            while(end<updates.size() && (updates[end].packed<=child.base.hi || i+1==page.count))++end;
            if(end>at) {
                const auto replacement=visit(child,updates.subspan(at,end-at),next_row_extent,delta,depth+1);
                require(replacement.size()<=cow::merged_branch_cap-merged.size(),"addressed page bounded child replacement scratch");
                merged.insert(merged.end(),replacement.begin(),replacement.end());
            } else {
                require(merged.size()<cow::merged_branch_cap,"addressed page bounded branch scratch");merged.push_back(child);
            }
            at=end;
        }
        require(at==updates.size(),"addressed page exact route of all changed keys");
        receipt_.peak_merged_branch=std::max(receipt_.peak_merged_branch,Word(merged.size()));
        return partition<Ref>(merged,p::branch_max,&page,[&](auto chunk,const Page* old){
            return put_branch(chunk,next_row_extent,delta,old);});
    }
    std::optional<Entry> find(Word packed) {
        auto ref=generation_.root;
        for(Word depth=1;depth<=cow::depth_cap;++depth) {
            receipt_.max_lookup_depth=std::max(receipt_.max_lookup_depth,depth);
            const auto& page=open(ref);const auto raw=page.bytes();
            std::size_t lo=0,hi=page.count;
            if(page.leaf) {
                auto key=[&](std::size_t i) {
                    const auto at=p::header+i*p::leaf_bytes;
                    return (p::word(raw,at)<<55)|(p::word(raw,at+8)<<44)|p::word(raw,at+16);
                };
                while(lo<hi){const auto mid=lo+(hi-lo)/2;if(key(mid)<packed)lo=mid+1;else hi=mid;}
                if(lo<page.count && key(lo)==packed)return p::read_entry(raw,p::header+lo*p::leaf_bytes);
                return std::nullopt;
            }
            while(lo<hi){const auto mid=lo+(hi-lo)/2;if(p::word(raw,p::header+mid*ref_bytes+40)<packed)lo=mid+1;else hi=mid;}
            ref=read_ref(raw,p::header+std::min(lo,page.count-1)*ref_bytes);
        }
        throw std::runtime_error("addressed page bounded lookup depth");
    }
public:
    Owner(const std::filesystem::path& prior,const std::filesystem::path& staging,const Identity& identity,
        const Hash& trust,FrameStorage frame_storage=FrameStorage::separate_files)
        :staging_(staging) {
        require(std::filesystem::is_directory(prior) && !std::filesystem::is_symlink(prior) &&
            std::filesystem::equivalent(prior.parent_path(),staging.parent_path()) &&
            !std::filesystem::exists(staging) && !std::filesystem::is_symlink(staging),
            "addressed page fresh isolated sibling staging owner");
        std::array<unsigned char,frame_bytes> raw{};p::read_file(prior/"generation32.bin",raw,frame_bytes);
        const auto pp=prior/"pages32.bin",rp=prior/"rows32.bin";
        require(std::filesystem::is_regular_file(pp) && !std::filesystem::is_symlink(pp) &&
            std::filesystem::is_regular_file(rp) && !std::filesystem::is_symlink(rp),
            "addressed page regular immutable prefix files");
        const auto physical_pages=std::filesystem::file_size(pp),physical_rows=std::filesystem::file_size(rp);
        generation_=parse_frame(raw,trust,identity,32,physical_rows,physical_pages);
        require(generation_.rows==physical_rows && generation_.pages==physical_pages,
            "addressed page exact admitted initial prefix extents");
        require(std::filesystem::create_directory(staging),"addressed page create isolated staging directory");
        pages_.emplace(pp,staging/"pages.delta",page_log_cap);
        rows_.emplace(rp,staging/"rows.delta",row_log_cap);
        receipt_.page_stream_opens=pages_->opens();receipt_.row_stream_opens=rows_->opens();receipt_.frame_read_calls=1;
        open(generation_.root);
        if(frame_storage==FrameStorage::packed_suffix) {
            frames_.emplace(staging/"generations.delta",std::ios::binary);
            require(bool(*frames_),"addressed page isolated generation suffix open");
        }
    }
    Result lookup(Word key) {
        require(receipt_.lookup_queries<p::query_cap,"addressed page bounded query inventory");
        p::valid_key(key);++receipt_.lookup_queries;
        Result result{};result.entry=find(key);
        if(result.entry && result.entry->present) {
            const auto& e=*result.entry;result.size=static_cast<std::size_t>(e.size);
            auto raw=std::span(result.record).first(result.size);
            rows_->read(e.offset,raw,generation_.rows);
            cow::validate_appended_record(e,raw,generation_.epoch,e.offset);
            ++receipt_.record_reads;receipt_.record_bytes+=e.size;
            receipt_.row_prefix_reads=rows_->prefix_reads();receipt_.row_suffix_reads=rows_->suffix_reads();
        }
        return result;
    }
    void advance(Word epoch,std::span<const Entry> changes,Bytes segment) {
        require(epoch==generation_.epoch+1 && epoch<=48 && !changes.empty() && changes.size()<=cow::changes_cap &&
            segment.size()<=row_log_cap-generation_.rows && pages_->extent()==generation_.pages && rows_->extent()==generation_.rows,
            "addressed page exact next bounded epoch");
        std::array<const Entry*,cow::changes_cap> live{};
        std::size_t used=0;Word previous=0;
        for(std::size_t i=0;i<changes.size();++i) {
            const auto& e=changes[i];const auto checked=p::read_entry(e.wire,0);
            require(checked.wire==e.wire && checked.packed==e.packed && checked.shape==e.shape && checked.offset==e.offset &&
                checked.size==e.size && checked.present==e.present && checked.record==e.record && checked.payload==e.payload &&
                checked.regret_cells==e.regret_cells && checked.average_cells==e.average_cells && checked.policy_cells==e.policy_cells,
                "addressed page exact parsed update descriptor");
            require(i==0 || previous<e.packed,"addressed page sorted unique epoch updates");previous=e.packed;
            if(e.present)live[used++]=&e;
        }
        std::sort(live.begin(),live.begin()+static_cast<std::ptrdiff_t>(used),[](const Entry* a,const Entry* b){return a->offset<b->offset;});
        std::size_t at=0;
        for(std::size_t i=0;i<used;++i) {
            const auto& e=*live[i];
            require(e.size<=segment.size()-at,"addressed page exact new segment extent");
            cow::validate_appended_record(e,segment.subspan(at,static_cast<std::size_t>(e.size)),epoch,generation_.rows+at);
            at+=static_cast<std::size_t>(e.size);
        }
        require(at==segment.size(),"addressed page exhaustive contiguous row delta");
        DeltaHash delta(page_delta_domain);const auto next_rows=generation_.rows+segment.size();
        auto roots=visit(generation_.root,changes,next_rows,delta,1);
        while(roots.size()>1)roots=partition<Ref>(roots,p::branch_max,nullptr,[&](auto group,const Page* old){
            return put_branch(group,next_rows,delta,old);});
        require(roots.size()==1 && roots.front().base.aggregate[0]<=p::index_cap,"addressed page bounded successor root");
        require(rows_->append(segment)==generation_.rows,"addressed page exact row delta append");
        Generation successor{epoch,rows_->extent(),pages_->extent(),generation_.rows,generation_.pages,generation_.identity,
            p::hash(frame_wire(generation_),frame_domain),p::hash(segment,row_delta_domain),delta.finish(),roots.front()};
        const auto frame=frame_wire(successor);successor.check();
        pages_->flush();rows_->flush();
        if(frames_) {
            frames_->write(reinterpret_cast<const char*>(frame.data()),static_cast<std::streamsize>(frame.size()));
            frames_->flush();
            require(bool(*frames_),"addressed page exact isolated generation suffix append");
        } else {
            cow::write_fresh(staging_/("generation"+std::to_string(epoch)+".bin"),frame);
        }
        generation_=successor;++receipt_.epochs;receipt_.changes+=changes.size();receipt_.appended_records+=used;
        receipt_.row_append_bytes+=segment.size();receipt_.row_segment_writes=rows_->append_calls();++receipt_.frame_write_calls;
    }
    [[nodiscard]] const Generation& generation() const noexcept{return generation_;}
    [[nodiscard]] const Receipt& receipt() const {
        require(receipt_.page_reads==receipt_.page_prefix_reads+receipt_.page_suffix_reads &&
            receipt_.record_reads==receipt_.row_prefix_reads+receipt_.row_suffix_reads &&
            receipt_.page_writes==pages_->append_calls() && receipt_.frame_write_calls==receipt_.epochs &&
            receipt_.page_stream_opens==2 && receipt_.row_stream_opens==2 && receipt_.frame_read_calls==1,
            "addressed page exact physical stream operation receipt");
        return receipt_;
    }
};
static_assert(sizeof(Owner)<=48*1024,"addressed page fixed owner/cache metadata bound");

}
