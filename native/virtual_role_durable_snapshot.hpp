#pragma once
// Canonical bounded cross-process candidate format for the cold owner.
// A caller must supply an independently trusted manifest digest and identity,
// hold an exclusive generation lock, and atomically publish a generation pointer.
// This format does not implement locking, fsync, crash recovery or publication.
#ifndef OPENPOKER_ROLE_COLD_DURABLE_BATCH
#error "durable snapshot requires the cold batch owner"
#endif
#include "virtual_role_cold_rows.hpp"
#include <array>
#include <span>
#include <vector>

namespace openpoker::virtual_role_durable_snapshot {
namespace cold=virtual_role_cold_rows;
using Digest=cold::BatchDigest;
struct Identity {std::array<unsigned char,32> game{},profile{},seed{};bool operator==(const Identity&)const=default;};
struct Manifest {Identity identity{};cold::BatchSnapshot snapshot{};Digest cold_digest{};};
inline constexpr std::array<unsigned char,8> outer_magic{'O','P','L','D','B','M','0','1'};
inline constexpr std::array<unsigned char,8> inner_magic{'O','P','L','D','B','S','0','1'};
inline constexpr std::uint64_t max_entries=cold::max_directory_rows,max_extent=8*1024*1024;
inline constexpr std::size_t fixed_bytes=8+8+96+8+8+5*8+64;
inline constexpr std::size_t max_bytes=fixed_bytes+64*max_entries;
inline constexpr std::uint64_t work_bound=4096+32*max_bytes;
static_assert(work_bound<=cold::work_cap && max_bytes<=512*1024);
inline void append_word(std::vector<unsigned char>& out,std::uint64_t w){for(unsigned i=0;i<8;++i)out.push_back(static_cast<unsigned char>(w>>(8*i)));}
inline void validate(const cold::BatchSnapshot& s) {
    cold::require(s.absolute_end>0 && s.absolute_end<=63 && s.extent<=max_extent &&
        s.entries.size()<=max_entries && s.visible<=s.entries.size() && s.live_bytes<=s.extent,
        "durable snapshot bounds");
    std::optional<cold::Key> previous;std::uint64_t visible=0,live=0;
    for(const auto& e:s.entries) {
        cold::validate_shape(e.shape,1326);const auto k=cold::key(e.shape);
        cold::require(!previous || *previous<k,"durable snapshot sorted unique keys");previous=k;
        if(e.present) {cold::require(e.size>=cold::compact::minimum && e.size<=cold::compact::maximum &&
            e.offset<=s.extent && e.size<=s.extent-e.offset,"durable snapshot entry range");++visible;live+=e.size;}
        else cold::require(!e.offset && !e.size,"durable snapshot absent canonical form");
    }
    cold::require(visible==s.visible && live==s.live_bytes,"durable snapshot live census");
}
inline std::vector<unsigned char> encode(const Manifest& m) {
    validate(m.snapshot);std::vector<unsigned char> b;b.reserve(fixed_bytes+64*m.snapshot.entries.size());
    b.insert(b.end(),outer_magic.begin(),outer_magic.end());append_word(b,1);
    for(const auto* id:{&m.identity.game,&m.identity.profile,&m.identity.seed})b.insert(b.end(),id->begin(),id->end());
    b.insert(b.end(),inner_magic.begin(),inner_magic.end());append_word(b,1);
    const auto& s=m.snapshot;append_word(b,s.absolute_end);append_word(b,s.extent);append_word(b,s.live_bytes);append_word(b,s.visible);append_word(b,s.entries.size());
    for(auto w:m.cold_digest)append_word(b,w);
    for(const auto& e:s.entries){append_word(b,e.shape.actor);append_word(b,e.shape.holding);append_word(b,e.shape.ordinal);
        append_word(b,e.shape.source);append_word(b,e.shape.actions);append_word(b,e.offset);append_word(b,e.size);append_word(b,e.present?1:0);}
    cold::require(b.size()==fixed_bytes+64*s.entries.size() && b.size()<=max_bytes,"durable snapshot encoded extent");return b;
}
inline Digest digest(std::span<const unsigned char> bytes) {
    cold::require(bytes.size()<=max_bytes,"durable manifest digest extent");cold::BatchHasher h;h.add(bytes);return h.finish();
}
class Reader {
    std::span<const unsigned char> b_;std::size_t at_=0;
public:
    explicit Reader(std::span<const unsigned char> b):b_(b){}
    std::span<const unsigned char> take(std::size_t n){cold::require(n<=b_.size()-at_,"durable snapshot truncated");auto r=b_.subspan(at_,n);at_+=n;return r;}
    std::uint64_t word(){const auto a=take(8);std::uint64_t w=0;for(unsigned i=0;i<8;++i)w|=std::uint64_t(a[i])<<(8*i);return w;}
    bool end()const{return at_==b_.size();}
};
inline Manifest decode(std::span<const unsigned char> bytes,const Digest& expected,const Identity& identity,std::uint64_t expected_epoch) {
    cold::require(bytes.size()>=fixed_bytes && bytes.size()<=max_bytes && digest(bytes)==expected,"durable manifest trusted digest or extent");
    Reader r(bytes);const auto magic=r.take(8);cold::require(std::equal(magic.begin(),magic.end(),outer_magic.begin()) && r.word()==1,"durable manifest version");
    Manifest m;for(auto* id:{&m.identity.game,&m.identity.profile,&m.identity.seed}){auto a=r.take(32);std::copy(a.begin(),a.end(),id->begin());}
    cold::require(m.identity==identity,"durable manifest game profile seed identity");
    const auto inner=r.take(8);cold::require(std::equal(inner.begin(),inner.end(),inner_magic.begin()) && r.word()==1,"durable snapshot version");
    auto& s=m.snapshot;s.absolute_end=r.word();s.extent=r.word();s.live_bytes=r.word();s.visible=r.word();const auto n=r.word();
    cold::require(s.absolute_end==expected_epoch && n<=max_entries && bytes.size()==fixed_bytes+64*n,"durable manifest epoch or exact extent");
    for(auto& w:m.cold_digest)w=r.word();
    s.entries.reserve(static_cast<std::size_t>(n));
    for(std::uint64_t i=0;i<n;++i){cold::BatchEntry e;e.shape={r.word(),r.word(),r.word(),r.word(),r.word()};e.offset=r.word();e.size=r.word();
        const auto present=r.word();cold::require(present<=1,"durable snapshot boolean canonical form");e.present=present!=0;s.entries.push_back(e);}
    cold::require(r.end(),"durable snapshot trailing bytes");validate(s);return m;
}
} // namespace openpoker::virtual_role_durable_snapshot
