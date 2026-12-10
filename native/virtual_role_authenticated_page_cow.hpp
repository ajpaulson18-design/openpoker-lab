#pragma once
// Deterministic bounded native immutable successor-object construction.
// This is a staging primitive, not an OS-level writer lock or publication API.
#include "virtual_role_authenticated_pages.hpp"
#include <vector>

namespace openpoker::virtual_role_authenticated_page_cow {
namespace p=virtual_role_authenticated_pages;
namespace cold=virtual_role_cold_rows;
using p::Word;using p::Hash;using p::Aggregate;using p::Bytes;using p::Entry;using p::Ref;
using p::require;
inline constexpr std::size_t changes_cap=64;
inline constexpr std::size_t merged_leaf_cap=p::leaf_max+changes_cap;
inline constexpr std::size_t merged_branch_cap=p::branch_max+changes_cap;
// A valid independently audited <=1,600-key balanced tree has depth <=3.
// The extra level admits construction of a successor root; do not use a
// caller-supplied large resource limit to admit arbitrary unaudited trees.
inline constexpr unsigned depth_cap=4;

inline void set_word(std::span<unsigned char> raw,std::size_t at,Word value) {
    require(at<=raw.size() && 8<=raw.size()-at,"page COW bounded output word");
    for(std::size_t i=0;i<8;++i)raw[at+i]=static_cast<unsigned char>(value>>(8*i));
}
inline void set_bytes(std::span<unsigned char> raw,std::size_t at,Bytes value) {
    require(at<=raw.size() && value.size()<=raw.size()-at,"page COW bounded output bytes");
    std::copy(value.begin(),value.end(),raw.begin()+static_cast<std::ptrdiff_t>(at));
}
inline void set_magic(std::span<unsigned char> raw,std::size_t at,std::string_view magic) {
    require(at<=raw.size() && magic.size()<=raw.size()-at,"page COW bounded output magic");
    for(std::size_t i=0;i<magic.size();++i)raw[at+i]=static_cast<unsigned char>(magic[i]);
}
inline void set_ref(std::span<unsigned char> out,std::size_t at,const Ref& ref) {
    set_bytes(out,at,ref.digest);set_word(out,at+32,ref.lo);set_word(out,at+40,ref.hi);
    for(std::size_t i=0;i<ref.aggregate.size();++i)set_word(out,at+48+8*i,ref.aggregate[i]);
}
inline void add_membership(p::Generation& generation,Word packed) {
    std::array<unsigned char,8> raw{};set_word(raw,0,packed);
    const auto h=p::hash(raw,p::membership_domain);
    for(std::size_t i=0;i<8;i+=2) {
        const auto bit=(std::size_t(h[i])|(std::size_t(h[i+1])<<8))%p::filter_bits;
        generation.filter[bit/8]|=static_cast<unsigned char>(1U<<(bit%8));
    }
}
inline std::array<unsigned char,p::generation_bytes> generation_wire(const p::Generation& generation) {
    std::array<unsigned char,p::generation_bytes> result{};
    set_magic(result,0,"OPLMPG01");set_word(result,8,generation.epoch);set_word(result,16,generation.extent);
    set_ref(result,24,generation.root);set_bytes(result,24+p::ref_bytes,generation.filter);
    return result;
}
inline void validate_appended_record(const Entry& e,Bytes bytes,Word epoch,Word cursor) {
    require(e.present==1 && e.offset==cursor && e.size==bytes.size() &&
        e.size<=p::backing_cap-cursor && p::hash(bytes,p::row_domain)==e.record,
        "page COW exact new contiguous authenticated compact record");
    cold::Record raw{};
    std::copy(bytes.begin(),bytes.end(),raw.begin());
    cold::compact::unpack(raw,bytes.size());
    cold::validate_record(raw,e.shape,epoch,1326);
    Word payload=2048+64*e.shape.actions;
    bool r=false,a=false,policy=false;
    for(std::size_t i=0;i<e.shape.actions;++i) {
        const auto at=cold::descriptor_bytes+i*cold::action_bytes;
        const auto rb=p::regret_bits(raw,at);
        const auto average=cold::word(raw,at+48),probability=cold::word(raw,at+56);
        payload+=rb+static_cast<std::size_t>(std::bit_width(average));
        r=r||rb;a=a||average;policy=policy||probability!=cold::compact::share(e.shape.actions,i);
    }
    require(payload==e.payload && e.regret_cells==e.shape.actions*static_cast<Word>(r) &&
        e.average_cells==e.shape.actions*static_cast<Word>(a) &&
        e.policy_cells==e.shape.actions*static_cast<Word>(policy),
        "page COW exact new row payload and typed family census");
    const auto extent=cold::compact::pack(raw,static_cast<std::size_t>(e.shape.actions));
    require(extent==bytes.size() && std::equal(bytes.begin(),bytes.end(),raw.begin()),
        "page COW exact canonical compact record roundtrip");
}
inline void write_fresh(const std::filesystem::path& path,Bytes raw) {
    // The containing staging directory is isolated and fresh, with a single
    // named owner. An externally shared directory requires the later exclusive
    // creation/atomic publication contract; this function does NOT provide it.
    require(!std::filesystem::exists(path) && !std::filesystem::is_symlink(path),
        "page COW may not overwrite a staged artifact");
    std::ofstream out(path,std::ios::binary|std::ios::out);
    require(bool(out),"page COW stage artifact open");
    out.write(reinterpret_cast<const char*>(raw.data()),static_cast<std::streamsize>(raw.size()));
    out.close();require(bool(out),"page COW exact staged artifact close");
}
struct Receipt {
    Word page_reads=0,page_bytes=0,page_hits=0,peak_cached_pages=0;
    Word new_pages=0,new_page_bytes=0,dedup_pages=0,dedup_bytes=0;
    Word epochs=0,changes=0,live_records=0,append_bytes=0,peak_depth=0;
    Word peak_merged_leaf=0,peak_merged_branch=0;
    [[nodiscard]] std::array<Word,15> values() const {
        return {page_reads,page_bytes,page_hits,peak_cached_pages,new_pages,new_page_bytes,dedup_pages,dedup_bytes,
            epochs,changes,live_records,append_bytes,peak_depth,peak_merged_leaf,peak_merged_branch};
    }
};
class Builder final {
    struct Slot {p::Page page{};Word age=0;bool used=false;};
    std::filesystem::path prior_,staging_;
    std::array<Slot,p::cache_pages> cache_{};
    Word clock_=0;
    p::Generation generation_{};
    Receipt receipt_{};

    std::filesystem::path artifact(const Hash& mark,bool staged) const {
        return (staged?staging_:prior_)/"pages"/(p::hex(mark)+".bin");
    }
    std::filesystem::path existing(const Hash& mark) const {
        const auto original=artifact(mark,false),candidate=artifact(mark,true);
        const auto original_exists=std::filesystem::exists(original)||std::filesystem::is_symlink(original);
        const auto candidate_exists=std::filesystem::exists(candidate)||std::filesystem::is_symlink(candidate);
        require(!(original_exists&&candidate_exists),"page COW unique immutable object path");
        return original_exists?original:candidate;
    }
    p::Page open(const Ref& ref) {
        ++clock_;
        for(auto& slot:cache_)if(slot.used && slot.page.ref.digest==ref.digest) {
            require(slot.page.ref==ref,"page COW exact cached authenticated reference");
            ++receipt_.page_hits;slot.age=clock_;
            return slot.page; // Value snapshot: recursive child visits may evict this page.
        }
        Slot* selected=nullptr;
        for(auto& slot:cache_)if(!slot.used){selected=&slot;break;}
        if(!selected)selected=&*std::min_element(cache_.begin(),cache_.end(),[](const Slot& a,const Slot& b){return a.age<b.age;});
        selected->used=false;
        selected->page.size=p::read_file(existing(ref.digest),selected->page.raw,p::header+1);
        p::validate_page(selected->page,ref);
        selected->used=true;selected->age=clock_;
        ++receipt_.page_reads;receipt_.page_bytes+=selected->page.size;
        Word used=0;for(const auto& slot:cache_)used+=static_cast<Word>(slot.used);
        receipt_.peak_cached_pages=std::max(receipt_.peak_cached_pages,used);
        return selected->page;
    }
    Ref put(p::Page page,Ref ref) {
        ref.digest=p::hash(page.bytes(),p::page_domain);
        p::validate_page(page,ref);
        const auto path=existing(ref.digest);
        if(std::filesystem::exists(path)||std::filesystem::is_symlink(path)) {
            std::array<unsigned char,p::page_cap> known{};
            const auto size=p::read_file(path,known,p::header+1);
            require(size==page.size && std::equal(page.bytes().begin(),page.bytes().end(),known.begin()),
                "page COW immutable content-address collision");
            ++receipt_.dedup_pages;receipt_.dedup_bytes+=size;
        } else {
            write_fresh(artifact(ref.digest,true),page.bytes());
            ++receipt_.new_pages;receipt_.new_page_bytes+=page.size;
        }
        return ref;
    }
    static void head(p::Page& page,bool leaf,std::size_t n,const Ref& ref) {
        set_magic(page.raw,0,"OPLMPI01");set_word(page.raw,8,leaf?0:1);set_word(page.raw,16,n);
        set_word(page.raw,24,ref.lo);set_word(page.raw,32,ref.hi);
        for(std::size_t i=0;i<ref.aggregate.size();++i)set_word(page.raw,40+8*i,ref.aggregate[i]);
        page.size=p::header+n*(leaf?p::leaf_bytes:p::ref_bytes);
    }
    Ref put_leaf(std::span<const Entry> entries) {
        require(!entries.empty() && entries.size()<=p::leaf_max,"page COW bounded leaf group");
        p::Page page{};Ref ref{};
        ref.lo=entries.front().packed;ref.hi=entries.back().packed;
        for(const auto& e:entries)ref.aggregate=p::add(ref.aggregate,e.aggregate());
        p::valid_aggregate(ref.aggregate);
        head(page,true,entries.size(),ref);
        for(std::size_t i=0;i<entries.size();++i)set_bytes(page.raw,p::header+i*p::leaf_bytes,entries[i].wire);
        return put(std::move(page),ref);
    }
    Ref put_branch(std::span<const Ref> refs) {
        require(!refs.empty() && refs.size()<=p::branch_max,"page COW bounded branch group");
        p::Page page{};Ref ref{};
        ref.lo=refs.front().lo;ref.hi=refs.back().hi;
        for(const auto& r:refs)ref.aggregate=p::add(ref.aggregate,r.aggregate);
        p::valid_aggregate(ref.aggregate);
        head(page,false,refs.size(),ref);
        for(std::size_t i=0;i<refs.size();++i)set_ref(page.raw,p::header+i*p::ref_bytes,refs[i]);
        return put(std::move(page),ref);
    }
    template<class T,class F>
    static std::vector<Ref> partition(std::span<const T> items,std::size_t cap,F emit) {
        require(!items.empty(),"page COW nonempty balanced partition");
        const auto count=(items.size()+cap-1)/cap;
        const auto base=items.size()/count,extra=items.size()%count;
        std::vector<Ref> refs;refs.reserve(count);
        std::size_t at=0;
        for(std::size_t i=0;i<count;++i) {
            const auto size=base+static_cast<std::size_t>(i<extra);
            refs.push_back(emit(items.subspan(at,size)));at+=size;
        }
        require(at==items.size(),"page COW exact partition coverage");
        return refs;
    }
    std::vector<Ref> visit(const Ref& ref,std::span<const Entry> updates,unsigned depth) {
        require(depth<=depth_cap && !updates.empty() && updates.size()<=changes_cap,
            "page COW bounded update traversal");
        receipt_.peak_depth=std::max(receipt_.peak_depth,Word(depth));
        const auto page=open(ref);const auto bytes=page.bytes();
        if(page.leaf) {
            std::vector<Entry> merged;merged.reserve(page.count+updates.size());
            std::size_t at=0;
            for(std::size_t i=0;i<page.count;++i) {
                auto old=p::read_entry(bytes,p::header+i*p::leaf_bytes);
                while(at<updates.size() && updates[at].packed<old.packed)merged.push_back(updates[at++]);
                if(at<updates.size() && updates[at].packed==old.packed) {
                    require(updates[at].shape==old.shape,"page COW immutable descriptor shape on upsert");
                    merged.push_back(updates[at++]);
                } else merged.push_back(std::move(old));
            }
            while(at<updates.size())merged.push_back(updates[at++]);
            require(merged.size()<=merged_leaf_cap,"page COW bounded merged leaf scratch");
            receipt_.peak_merged_leaf=std::max(receipt_.peak_merged_leaf,Word(merged.size()));
            return partition<Entry>(merged,p::leaf_max,[this](auto group){return put_leaf(group);});
        }
        std::vector<Ref> children;children.reserve(page.count+updates.size());
        std::size_t at=0;
        for(std::size_t i=0;i<page.count;++i) {
            const auto child=p::read_ref(bytes,p::header+i*p::ref_bytes);
            std::size_t end=at;
            while(end<updates.size() && (updates[end].packed<=child.hi || i+1==page.count))++end;
            if(end>at) {
                const auto replacement=visit(child,updates.subspan(at,end-at),depth+1);
                require(replacement.size()<=merged_branch_cap-children.size(),"page COW bounded child replacement scratch");
                children.insert(children.end(),replacement.begin(),replacement.end());
            } else {
                require(children.size()<merged_branch_cap,"page COW bounded child scratch");
                children.push_back(child);
            }
            at=end;
        }
        require(at==updates.size() && children.size()<=merged_branch_cap,"page COW exact update routing");
        receipt_.peak_merged_branch=std::max(receipt_.peak_merged_branch,Word(children.size()));
        return partition<Ref>(children,p::branch_max,[this](auto group){return put_branch(group);});
    }
public:
    Builder(const std::filesystem::path& prior,const std::filesystem::path& staging,const Hash& trust)
        :prior_(prior),staging_(staging) {
        require(std::filesystem::is_directory(prior_) && !std::filesystem::is_symlink(prior_) &&
            std::filesystem::is_directory(prior_/"pages") && !std::filesystem::is_symlink(prior_/"pages"),
            "page COW prior immutable object directory");
        require(std::filesystem::equivalent(prior_.parent_path(),staging_.parent_path()) &&
            !std::filesystem::exists(staging_) && !std::filesystem::is_symlink(staging_),
            "page COW fresh isolated staging directory");
        std::array<unsigned char,p::generation_bytes> raw{};
        p::read_file(prior_/"generation32.bin",raw,p::generation_bytes);
        generation_=p::parse_generation(raw,trust,32);
        const auto backing=prior_/"rows32.bin";
        require(std::filesystem::is_regular_file(backing) && !std::filesystem::is_symlink(backing) &&
            std::filesystem::file_size(backing)==generation_.extent,
            "page COW exact prior backing extent");
        require(std::filesystem::create_directory(staging_) && std::filesystem::create_directory(staging_/"pages"),
            "page COW create isolated staging directory");
        open(generation_.root);
    }
    // Records are concatenated in their exact append-offset order. Descriptor
    // upserts are sorted by canonical key, independently of record append order.
    void advance(Word epoch,std::span<const Entry> updates,Bytes segment) {
        require(epoch==generation_.epoch+1 && epoch<=48 && !updates.empty() && updates.size()<=changes_cap &&
            segment.size()<=p::backing_cap-generation_.extent,"page COW named next epoch and bounded update");
        std::array<const Entry*,changes_cap> live{};
        std::size_t count=0;Word previous=0;
        for(std::size_t i=0;i<updates.size();++i) {
            const auto& e=updates[i];
            const auto checked=p::read_entry(e.wire,0);
            require(checked.wire==e.wire && checked.packed==e.packed && checked.shape==e.shape &&
                checked.offset==e.offset && checked.size==e.size && checked.present==e.present &&
                checked.record==e.record && checked.payload==e.payload &&
                checked.regret_cells==e.regret_cells && checked.average_cells==e.average_cells && checked.policy_cells==e.policy_cells,
                "page COW exact parsed update descriptor");
            require(i==0 || previous<e.packed,"page COW sorted unique epoch upserts");
            previous=e.packed;
            if(e.present)live[count++]=&e;
        }
        std::sort(live.begin(),live.begin()+static_cast<std::ptrdiff_t>(count),
            [](const Entry* a,const Entry* b){return a->offset<b->offset;});
        std::size_t at=0;
        for(std::size_t i=0;i<count;++i) {
            const auto& e=*live[i];
            require(e.size<=segment.size()-at,"page COW exact segment record extent");
            validate_appended_record(e,segment.subspan(at,static_cast<std::size_t>(e.size)),epoch,generation_.extent+at);
            at+=static_cast<std::size_t>(e.size);
        }
        require(at==segment.size(),"page COW exact exhaustive append segment");
        auto roots=visit(generation_.root,updates,1);
        while(roots.size()>1)roots=partition<Ref>(roots,p::branch_max,[this](auto group){return put_branch(group);});
        require(roots.size()==1 && roots[0].aggregate[0]<=p::index_cap,"page COW bounded successor root index");
        auto successor=generation_;successor.epoch=epoch;successor.extent+=segment.size();successor.root=roots[0];
        for(const auto& e:updates)add_membership(successor,e.packed);
        require(successor.root.aggregate[7]<=successor.extent,"page COW successor live bytes within backing extent");
        const auto raw=generation_wire(successor);
        require(p::parse_generation(raw,p::hash(raw,p::generation_domain),epoch).root==successor.root,
            "page COW exact authenticated staged successor frame");
        write_fresh(staging_/("segment"+std::to_string(epoch)+".bin"),segment);
        write_fresh(staging_/("generation"+std::to_string(epoch)+".bin"),raw);
        generation_=successor;
        ++receipt_.epochs;receipt_.changes+=updates.size();receipt_.live_records+=count;receipt_.append_bytes+=segment.size();
    }
    [[nodiscard]] const p::Generation& generation() const noexcept{return generation_;}
    [[nodiscard]] const Receipt& receipt() const noexcept{return receipt_;}
};
static_assert(sizeof(Builder)<=48*1024,"page COW fixed cache/owner metadata bound");
}
