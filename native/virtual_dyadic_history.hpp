#pragma once
// Literal card-free path + complete visible prefix. No shared-state row alias.
#include "full_deck_public_chance.hpp"
#include "virtual_betting_template.hpp"
#include <algorithm>
#include <array>
#include <atomic>
#include <bit>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <memory>
#include <span>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

namespace openpoker::virtual_dyadic_history {
namespace betting = virtual_betting_template;
struct Limits {
    std::size_t nodes=250000, entries=2000000, owned_bytes=32*1024*1024, depth=64;
    std::uint64_t work=500000000;
};
struct Receipt {
    std::uint64_t work=0;
    std::size_t nodes=0, entries=0, owned_bytes=0, max_depth=0,
                peak_scratch_entries=0,peak_total_bytes=0;
};
class Error final : public std::runtime_error {
public: explicit Error(const char* message):std::runtime_error(message){}
};
class History final {
    struct Occurrence {
        std::array<std::size_t,20> children{};
        std::array<char,64> incoming{};
        std::size_t source=0,parent=0,depth=0,count=0,incoming_size=0,visible=0;
        betting::Phase phase=betting::Phase::decision;
        std::uint8_t next_street=0,actor=0;
        bool reveal=false;
        std::uint8_t incoming_edge=0;
    };
    Limits limits_;
    mutable Receipt receipt_{};
    std::unique_ptr<Occurrence[]> paths_;
    std::size_t path_count_=0;
    std::uint64_t deck_mask_=0,generation_=0;
    mutable bool failed_=false;
    inline static std::atomic<std::uint64_t> next_generation_{1};
    static std::uint64_t generation() {
        auto value=next_generation_.load(std::memory_order_relaxed);
        for (unsigned i=0;i<64;++i) {
            if (value==UINT64_MAX) throw Error("history generation exhausted");
            if (next_generation_.compare_exchange_weak(value,value+1,std::memory_order_relaxed)) return value;
        }
        throw Error("history generation contention bound");
    }
    void charge(std::uint64_t work) const {
        if (work>limits_.work-receipt_.work) {failed_=true;throw Error("compact history work exceeded");}
        receipt_.work+=work;
    }
    std::uint64_t board_code(std::span<const std::uint8_t> board,std::uint64_t* checked_mask=nullptr) const {
        const auto n=board.size();
        if (n!=0 && n!=3 && n!=4 && n!=5) throw Error("compact history prefix length");
        if (n>=3 && !(board[0]<board[1] && board[1]<board[2])) throw Error("compact history flop order");
        std::uint64_t mask=0,code=static_cast<std::uint64_t>(n)<<30;
        for (std::size_t i=0;i<n;++i) {
            const auto c=board[i];
            if (c>=52 || !(deck_mask_&(std::uint64_t{1}<<c)) || (mask&(std::uint64_t{1}<<c)))
                throw Error("compact history foreign or repeated card");
            mask|=std::uint64_t{1}<<c;code|=static_cast<std::uint64_t>(c)<<(6*i);
        }
        if (checked_mask) *checked_mask=mask;
        return code;
    }
public:
    class Cursor final {
        friend class History;
        const History* owner_=nullptr;
        std::uint64_t generation_=0;
        std::uint32_t path_=0;
        std::uint8_t size_=0;
        std::array<std::uint8_t,5> board_{};
        std::uint64_t board_code_=0,board_mask_=0;
        Cursor(const History* owner,std::uint64_t gen,std::size_t path,std::size_t size,
               std::array<std::uint8_t,5> board,std::uint64_t code,std::uint64_t mask)
            :owner_(owner),generation_(gen),path_(static_cast<std::uint32_t>(path)),
             size_(static_cast<std::uint8_t>(size)),board_(board),board_code_(code),board_mask_(mask){}
    public: Cursor()=default;
    };
    static_assert(sizeof(Cursor)<=48,"compact cursor stack bound");
    // Authenticated by this owner once at public visit entry. The copied
    // cursor keeps the complete physical board identity during recursion.
    class Visit final {
        friend class History;
        Cursor cursor_;
        explicit Visit(const Cursor& cursor):cursor_(cursor){}
    };
    // Work units cover bounded scalar operations and fixed size loads/copies.
    // Entry uses the existing validation charge. The surrounding parent Visit
    // reservation covers the source/street comparison and key construction.
    // Actions add one validity check group, one indexed read and a cursor copy.
    // Reveals also cover a checked three-card pack, or four comparisons and
    // one card append, including code, mask and cursor construction.
    static constexpr std::uint64_t visit_action_work=16,visit_reveal_work=48;
    static_assert(sizeof(Visit)==sizeof(Cursor));
    struct DecisionKey {
        std::size_t ordinal,source,depth,actor,actions;
    };
    using DecisionPath = std::array<std::uint8_t,17>;
    static constexpr std::uint64_t decision_path_work=32;
private:
    const Occurrence& validate(Cursor c) const {
        if (failed_) throw Error("compact history owner failed");
        charge(8);
        if (c.owner_!=this || c.generation_!=generation_ || c.path_>=path_count_)
            throw Error("foreign compact history cursor");
        const auto& p=paths_[c.path_];
        if (c.size_!=p.visible) throw Error("compact history cursor prefix mismatch");
        return p;
    }
    [[nodiscard]] std::size_t encoded_ordinal(Cursor c) const {
        return static_cast<std::size_t>((static_cast<std::uint64_t>(c.path_)<<33)|c.board_code_);
    }
public:
    // Template construction is separately charged by the enclosing training owner.
    // This constructor captures literal path/token data; no borrowed source survives.
    explicit History(const betting::Template& source,
                     full_deck_public_chance::DeckDefinition deck,
                     Limits limits={}):limits_(limits) {
        static_assert(sizeof(std::size_t)>=8,"compact history keys require 64-bit size_t");
        if (!limits.nodes || limits.nodes>250000 || !limits.entries || limits.entries>2000000 ||
            !limits.owned_bytes || limits.owned_bytes>32*1024*1024 || !limits.depth || limits.depth>64 ||
            !limits.work || limits.work>500000000) throw Error("compact history reduce-only limits");
        charge(256);
        if (deck.count<9 || deck.count>52 ||
            (deck.mode!=full_deck_public_chance::DeckMode::full52 && deck.mode!=full_deck_public_chance::DeckMode::reduced_proof) ||
            (deck.mode==full_deck_public_chance::DeckMode::full52 && deck.count!=52)) throw Error("compact history deck mode");
        for (std::size_t i=0;i<deck.count;++i) {
            if (deck.cards[i]>=52 || (i && deck.cards[i-1]>=deck.cards[i])) throw Error("compact history deck order");
            deck_mask_|=std::uint64_t{1}<<deck.cards[i];
        }
        const auto count=source.receipt().logical_occurrences;
        if (count>UINT32_MAX) throw Error("compact history cursor path index overflow");
        if (!count || count>limits.nodes || count>((limits.entries-1)/32) ||
            count>(limits.owned_bytes/sizeof(Occurrence))) throw Error("compact literal history storage admission");
        if (source.receipt().history_suffix_only || source.root()>=source.nodes().size() ||
            source.nodes()[source.root()].state.street!=0 || source.receipt().max_depth>limits.depth)
            throw Error("compact history requires whole preflop root");
        // One fixed-size record, up to 20 child slots and 64 token bytes per literal
        // occurrence, with bounded source-menu validation. Reserve before allocation.
        charge(1024+4096*count);
        // Exact-sized record storage avoids implementation-dependent reserve
        // overcapacity in the logical owned-record byte admission.
        paths_=std::make_unique<Occurrence[]>(static_cast<std::size_t>(count));
        paths_[0].source=source.root();path_count_=1;
        for (std::size_t at=0;at<path_count_;++at) {
            const auto id=paths_[at].source;
            if (id>=source.nodes().size()) throw Error("compact history source edge");
            const auto& node=source.nodes()[id];
            const auto width=node.edges.size();
            if (node.state.street!=paths_[at].visible) throw Error("compact history source street mismatch");
            if (width>20 || paths_[at].depth>limits.depth) throw Error("compact history menu or depth");
            // At menu20, pairwise token equality may scan 64 bytes per pair.
            // The original fixed reservation covers menu4; charge larger menus
            // before their additional token loops, without changing old caps.
            const auto menu_work=256+224*width+32*width*(width?width-1:0);
            if (menu_work>4096) charge(menu_work-4096);
            if ((node.state.phase==betting::Phase::decision && (!width || node.state.actor>1)) ||
                (node.state.phase==betting::Phase::reveal && width!=1) ||
                ((node.state.phase==betting::Phase::fold || node.state.phase==betting::Phase::showdown) && width))
                throw Error("compact history source phase");
            paths_[at].phase=node.state.phase;paths_[at].actor=node.state.actor;
            paths_[at].next_street=node.state.next_street;paths_[at].count=width;
            for (std::size_t j=0;j<width;++j) {
                if (path_count_>=count) throw Error("compact history occurrence census mismatch");
                const auto& edge=node.edges[j];
                Occurrence child;child.source=edge.child;child.parent=at;child.depth=paths_[at].depth+1;
                child.incoming_edge=static_cast<std::uint8_t>(j);
                child.reveal=node.state.phase==betting::Phase::reveal;
                child.visible=child.reveal?node.state.next_street:paths_[at].visible;
                if (child.reveal) {
                    const auto old=paths_[at].visible;
                    if (!((old==0 && child.visible==3)||(old==3 && child.visible==4)||(old==4 && child.visible==5)))
                        throw Error("compact history reveal order");
                } else {
                    if (edge.action.token.empty() || edge.action.token.size()>64) throw Error("compact history action token width");
                    for (unsigned char c:edge.action.token) if (c<32 || c>126) throw Error("compact history action token text");
                    for (std::size_t k=0;k<j;++k) if (node.edges[k].action.token==edge.action.token)
                        throw Error("compact history duplicate action token");
                    child.incoming_size=edge.action.token.size();
                    std::copy(edge.action.token.begin(),edge.action.token.end(),child.incoming.begin());
                }
                paths_[at].children[j]=path_count_;paths_[path_count_++]=child;
            }
            receipt_.max_depth=std::max(receipt_.max_depth,paths_[at].depth);
        }
        if (path_count_!=count) throw Error("compact history incomplete literal census");
        receipt_.nodes=path_count_;receipt_.entries=32*path_count_+1;
        receipt_.owned_bytes=sizeof(Occurrence)*path_count_;generation_=generation();
        receipt_.peak_total_bytes=receipt_.owned_bytes;
    }
    History(const History&)=delete;History& operator=(const History&)=delete;
    History(History&&)=delete;History& operator=(History&&)=delete;
    [[nodiscard]] Cursor root() const {
        if (failed_) throw Error("compact history owner failed");
        charge(8);return Cursor(this,generation_,0,0,{},0,0);
    }
    [[nodiscard]] std::size_t ordinal(Cursor c) const {
        validate(c);
        charge(24);
        return encoded_ordinal(c);
    }
    [[nodiscard]] DecisionKey decision_key(Cursor c,DecisionPath* order=nullptr) const {
        const auto& p=validate(c);
        if (p.phase!=betting::Phase::decision) throw Error("compact history cursor is not a decision");
        charge(24);
        if (order) {
            if (p.depth>15) throw Error("ordered registration path depth exceeded");
            charge(decision_path_work);
            // A flop contributes three cards in place of one reveal edge.
            // Turn and river each contribute one card. Zero pads shorter paths.
            auto position=p.depth+(p.visible?2:0);
            std::fill_n(order->data()+position,order->size()-position,std::uint8_t{0});
            for (std::size_t at=c.path_;at;at=paths_[at].parent) {
                const auto& child=paths_[at];
                if (child.reveal) {
                    const auto first=paths_[child.parent].visible;
                    for (auto i=child.visible;i>first;--i)
                        (*order)[--position]=static_cast<std::uint8_t>(1+c.board_[i-1]);
                } else {
                    (*order)[--position]=static_cast<std::uint8_t>(1+child.incoming_edge);
                }
            }
        }
        return {encoded_ordinal(c),p.source,p.depth,p.actor,p.count};
    }
    // The returned views borrow the immutable occurrence records from History.
    void decision_actions(Cursor c,std::span<std::string_view> out) const {
        const auto& p=validate(c);
        if (p.phase!=betting::Phase::decision || out.size()>p.children.size() || out.size()!=p.count)
            throw Error("compact history decision menu extent");
        charge(16+16*out.size());
        for (std::size_t action=0;action<out.size();++action) {
            const auto index=p.children[action];
            if (index>=path_count_) throw Error("compact history decision child index");
            const auto& child=paths_[index];
            if (child.parent!=c.path_ || child.reveal || !child.incoming_size || child.incoming_size>child.incoming.size())
                throw Error("compact history decision child token");
            out[action]={child.incoming.data(),child.incoming_size};
        }
    }
    [[nodiscard]] std::size_t literal_ordinal(Cursor c) const {validate(c);return c.path_;}
    // Restore an already-owned decision directory key in this owner. This is
    // grammar validation, not authentication of an external policy history.
    // External inputs must still replay their full action/reveal sequence.
    [[nodiscard]] Cursor decision_cursor(std::uint64_t ordinal) {
        try {
            if (failed_) throw Error("compact history owner failed");
            charge(128+32*5);
            const auto path=ordinal>>33;
            const auto size=static_cast<std::size_t>((ordinal>>30)&7);
            if (path>=path_count_ || paths_[path].phase!=betting::Phase::decision ||
                paths_[path].visible!=size || (size!=0 && size!=3 && size!=4 && size!=5))
                throw Error("compact decision directory key shape");
            const auto cards=ordinal&((std::uint64_t{1}<<30)-1);
            if (cards>>(6*size)) throw Error("compact decision directory unused card bits");
            std::array<std::uint8_t,5> board{};
            for (std::size_t i=0;i<size;++i) board[i]=static_cast<std::uint8_t>((cards>>(6*i))&63);
            std::uint64_t mask=0;
            const auto code=board_code(std::span(board).first(size),&mask);
            if (code!=(ordinal&((std::uint64_t{1}<<33)-1)))
                throw Error("compact decision directory prefix code");
            return Cursor(this,generation_,static_cast<std::size_t>(path),size,board,code,mask);
        } catch (...) {failed_=true;throw;}
    }
    // External rows must reproduce the complete literal route with this
    // owner's regular action and reveal checks before Catalog registration.
    [[nodiscard]] Cursor replay_decision_cursor(std::uint64_t key) {
        try {
            const auto decoded=decision_cursor(key);
            const auto length=paths_[decoded.path_].depth;
            std::array<std::size_t,64> route{};
            if (length>route.size()) throw Error("compact decision replay depth");
            charge(32+16*length);
            std::size_t path=decoded.path_;
            for (std::size_t i=length;i>0;--i) {
                if (!path || path>=path_count_ || paths_[path].parent>=path)
                    throw Error("compact decision replay parent route");
                route[i-1]=path;
                path=paths_[path].parent;
            }
            if (path!=0) throw Error("compact decision replay incomplete route");
            auto cursor=root();
            for (std::size_t i=0;i<length;++i) {
                const auto& child=paths_[route[i]];
                if (child.reveal) {
                    if (child.visible>decoded.size_) throw Error("compact decision replay future prefix");
                    cursor=append_reveal(cursor,std::span(decoded.board_).first(child.visible));
                } else {
                    cursor=append_action(cursor,child.incoming_edge);
                }
                if (cursor.path_!=route[i]) throw Error("compact decision replay path differs");
            }
            if (ordinal(cursor)!=key || cursor.board_!=decoded.board_ || cursor.board_mask_!=decoded.board_mask_)
                throw Error("compact decision replay identity differs");
            return cursor;
        } catch (...) {failed_=true;throw;}
    }
    [[nodiscard]] std::size_t source_node(Cursor c) const {return validate(c).source;}
    [[nodiscard]] std::size_t depth(Cursor c) const {return validate(c).depth;}
    [[nodiscard]] std::size_t visible_size(Cursor c) const {validate(c);return c.size_;}
    [[nodiscard]] std::array<std::uint8_t,5> visible_board(Cursor c) const {validate(c);return c.board_;}
    // Fused visit check for callers that need both source identity and visible prefix size.
    [[nodiscard]] bool identity_matches(Cursor c,std::size_t source,std::size_t visible) const {
        const auto& p=validate(c);
        return p.source==source && c.size_==visible;
    }
    // Read-only physical deck binding; the caller reserves the <=52-card
    // validation in its own constructor ledger. No source is borrowed.
    [[nodiscard]] bool supports_deck(const full_deck_public_chance::DeckDefinition& deck) const noexcept {
        if (failed_ || deck.count<9 || deck.count>52 ||
            static_cast<std::size_t>(std::popcount(deck_mask_))!=deck.count) return false;
        std::uint64_t mask=0;
        for (std::size_t i=0;i<deck.count;++i) {
            if (deck.cards[i]>=52 || (i && deck.cards[i-1]>=deck.cards[i])) return false;
            mask|=std::uint64_t{1}<<deck.cards[i];
        }
        return mask==deck_mask_;
    }
    [[nodiscard]] Cursor append_action(Cursor c,std::size_t edge) {
        try {
            const auto& p=validate(c);charge(32);
            if (edge>=p.children.size() || p.phase!=betting::Phase::decision || edge>=p.count)
                throw Error("compact history invalid action");
            return Cursor(this,generation_,p.children[edge],c.size_,c.board_,c.board_code_,c.board_mask_);
        } catch (...) {failed_=true;throw;}
    }
private:
    [[nodiscard]] const Occurrence& live_visit(const Visit& visit) const {
        const auto& c=visit.cursor_;
        if (failed_ || c.owner_!=this || c.generation_!=generation_)
            throw Error("foreign or failed compact history visit");
        // The private constructor authenticates the path and street once.
        return paths_[c.path_];
    }
    [[nodiscard]] Cursor reveal_from(const Cursor& c,const Occurrence& p,
                                      std::span<const std::uint8_t> prefix) {
        std::array<std::uint8_t,5> board{};
        if (p.phase!=betting::Phase::reveal || prefix.size()!=p.next_street ||
            prefix.size()>board.size() || c.size_>prefix.size())
            throw Error("compact history invalid reveal phase");
        std::uint64_t code=0,mask=0;
        if (c.size_==0) {
            code=board_code(prefix,&mask);
            std::copy(prefix.begin(),prefix.end(),board.begin());
        } else {
            if (prefix.size()!=std::size_t{c.size_}+1)
                throw Error("compact history must reveal one card after flop");
            if (!std::equal(prefix.begin(),prefix.begin()+c.size_,c.board_.begin()))
                throw Error("compact history changed past card");
            const auto card=prefix[c.size_];
            if (card>=52) throw Error("compact history foreign or repeated card");
            const auto bit=std::uint64_t{1}<<card;
            if (!(deck_mask_&bit) || (c.board_mask_&bit))
                throw Error("compact history foreign or repeated card");
            board=c.board_;
            board[c.size_]=card;
            mask=c.board_mask_|bit;
            code=(c.board_code_&~(std::uint64_t{7}<<30))|
                (static_cast<std::uint64_t>(card)<<(6*c.size_))|
                (static_cast<std::uint64_t>(prefix.size())<<30);
        }
        return Cursor(this,generation_,p.children[0],prefix.size(),board,code,mask);
    }
public:
    [[nodiscard]] Cursor append_reveal(Cursor c,std::span<const std::uint8_t> prefix) {
        try {
            const auto& p=validate(c);charge(64);
            return reveal_from(c,p,prefix);
        } catch (...) {failed_=true;throw;}
    }
    [[nodiscard]] Visit enter_visit(const Cursor& c,std::size_t source,std::size_t visible,
                                    std::size_t& decision_ordinal) const {
        const auto& p=validate(c);
        if (p.source!=source || c.size_!=visible) throw Error("compact history visit identity differs");
        decision_ordinal=p.phase==betting::Phase::decision?encoded_ordinal(c):0;
        return Visit(c);
    }
    [[nodiscard]] Cursor visit_action(const Visit& visit,std::size_t edge) {
        try {
            charge(visit_action_work);
            const auto& p=live_visit(visit);
            if (p.phase!=betting::Phase::decision || edge>=p.count)
                throw Error("compact history visit action differs");
            auto child=visit.cursor_;
            // Construction checked every menu count and child extent.
            child.path_=static_cast<std::uint32_t>(p.children[edge]);
            return child;
        } catch (...) {failed_=true;throw;}
    }
    [[nodiscard]] Cursor visit_reveal(const Visit& visit,std::span<const std::uint8_t> prefix) {
        try {
            charge(visit_reveal_work);
            return reveal_from(visit.cursor_,live_visit(visit),prefix);
        } catch (...) {failed_=true;throw;}
    }
    // Export is charged separately; returned strings belong to the enclosing owner.
    [[nodiscard]] std::vector<std::string> materialize(Cursor c) {
        try {
            const auto depth=validate(c).depth;
            charge(128+192*depth);
            const auto scratch=4*depth+4,bytes=128*depth+128;
            if (scratch>limits_.entries-receipt_.entries || bytes>limits_.owned_bytes-receipt_.owned_bytes)
                throw Error("compact history export scratch admission");
            receipt_.peak_scratch_entries=std::max(receipt_.peak_scratch_entries,scratch);
            receipt_.peak_total_bytes=std::max(receipt_.peak_total_bytes,receipt_.owned_bytes+bytes);
            std::vector<std::string> result;result.reserve(depth);
            for (std::size_t at=c.path_;at;at=paths_[at].parent) {
                const auto& p=paths_[at];
                if (!p.reveal) result.emplace_back(p.incoming.data(),p.incoming_size);
                else {
                    constexpr char ranks[]="23456789TJQKA",suits[]="cdhs";
                    std::string token=p.visible==3?"flop@":p.visible==4?"turn@":"river@";
                    const auto first=p.visible==3?0:p.visible-1;
                    for (std::size_t i=first;i<p.visible;++i) {token+=ranks[c.board_[i]/4];token+=suits[c.board_[i]%4];}
                    result.push_back(std::move(token));
                }
            }
            std::reverse(result.begin(),result.end());return result;
        } catch (...) {failed_=true;throw;}
    }
    [[nodiscard]] const Receipt& receipt() const noexcept{return receipt_;}
    [[nodiscard]] bool failed() const noexcept{return failed_;}
};
} // namespace openpoker::virtual_dyadic_history
