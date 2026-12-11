#pragma once
#if defined(OPENPOKER_ROLE_DURABLE_INTERMEDIATE_CONTINUATION) && !defined(OPENPOKER_ROLE_COLD_DURABLE_TRAINING)
#error "durable intermediate continuation requires durable training"
#endif
#if defined(OPENPOKER_ROLE_COLD_DURABLE_TRAINING) && (!defined(OPENPOKER_ROLE_COLD_DURABLE_BATCH) || !defined(OPENPOKER_ROLE_FULL52_SUIT_ORBIT) || !defined(OPENPOKER_ROLE_COLD_BUDGET32))
#error "durable role training requires bounded full52 suit orbit and cold batch"
#endif
#if defined(OPENPOKER_ROLE_FULL52_SUIT_ORBIT) && !defined(OPENPOKER_ROLE_FULL52_UNIFORM)
#error "full52 suit orbit requires the full52 uniform proof carrier"
#endif
#if defined(OPENPOKER_ROLE_FULL52_UNIFORM) && (!defined(OPENPOKER_ROLE_FULL52_SAMPLED) || !defined(OPENPOKER_ROLE_PROOF11_EXPANDED) || !defined(OPENPOKER_ROLE_PROOF11_SAMPLED) || !defined(OPENPOKER_ROLE_COLD_COMPACT_APPEND) || !defined(OPENPOKER_ROLE_COLD_SHARED_READS) || defined(OPENPOKER_ROLE_PROOF11_T56))
#error "full52 uniform requires sampled expanded compact shared T32"
#endif
// Scoped role facade: the existing sparse Store remains the only policy owner.
// This is not a recursive-walk completeness proof or a longer learning contract.
#include "virtual_sparse_strategy_epoch.hpp"
#include "prepared_public_chance.hpp"
#ifdef OPENPOKER_ROLE_PHASE_DIAGNOSTICS
#include "virtual_role_phase_diagnostics.hpp"
#endif
#include <functional>
#include <memory>
#include <tuple>

namespace openpoker::virtual_opponent_role_epoch {
namespace e=virtual_sparse_strategy_epoch;
namespace h=virtual_dyadic_history;
namespace c=virtual_strategy_catalog;
namespace p=prepared_public_chance;
using Integer=e::Integer;
using Certificate=p::PreparedPublicChance::JointTicketCertificate;
using Key=std::tuple<std::size_t,std::size_t,std::size_t>;
inline constexpr std::size_t maximum_rows=204,maximum_slots=816,maximum_encounters=204;
enum class PersistentCarrier { canonical, compact, compact_resume, compact_continuous };
#ifdef OPENPOKER_ROLE_PROOF11_SAMPLED
enum class PhysicalProofDomain { nine, eleven
#ifdef OPENPOKER_ROLE_PROOF11_EXPANDED
    , eleven_expanded
#ifdef OPENPOKER_ROLE_FULL52_SAMPLED
    , full52_expanded
#ifdef OPENPOKER_ROLE_FULL52_UNIFORM
    , full52_uniform
#ifdef OPENPOKER_ROLE_FULL52_SUIT_ORBIT
    , full52_suit_orbit
#endif
#endif
#endif
#endif
};
#endif

struct Limits {
    std::size_t rows=maximum_rows,slots=maximum_slots,encounters=maximum_encounters;
    std::size_t catalog_blocks=408,holding_count=1326;
    std::uint64_t work=e::work_cap;
    std::size_t entries=e::entries_cap,payload_bits=e::payload_bits_cap;
    PersistentCarrier persistent=PersistentCarrier::canonical;
    bool omit_zero_families=false;
    bool omit_uniform_policies=false;
    std::size_t continuous_epochs=e::role_continuous_epochs;
    bool proof9_quality=false;
    bool proof9_scheduled=false;
    bool proof9_leased_catalog=false;
    bool proof9_direct_stage=false;
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
    bool proof9_cold_backing=false;
#endif
#ifdef OPENPOKER_ROLE_COLD_BUDGET32
    std::size_t total_rows=0,total_slots=0,total_encounters=0,total_quantized=0;
#endif
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
    e::DurableBatchLimits durable{};
#endif
#ifdef OPENPOKER_ROLE_PROOF11_SAMPLED
    PhysicalProofDomain proof_domain=PhysicalProofDomain::nine;
#endif
};
inline std::uint64_t proof_profile([[maybe_unused]] const Limits& l) noexcept {
#ifdef OPENPOKER_ROLE_PROOF11_SAMPLED
    if(l.proof_domain==PhysicalProofDomain::eleven)return 3;
#ifdef OPENPOKER_ROLE_PROOF11_EXPANDED
    if(l.proof_domain==PhysicalProofDomain::eleven_expanded)return 4;
#ifdef OPENPOKER_ROLE_FULL52_SAMPLED
    if(l.proof_domain==PhysicalProofDomain::full52_expanded)return 5;
#ifdef OPENPOKER_ROLE_FULL52_UNIFORM
    if(l.proof_domain==PhysicalProofDomain::full52_uniform)return 6;
#ifdef OPENPOKER_ROLE_FULL52_SUIT_ORBIT
    if(l.proof_domain==PhysicalProofDomain::full52_suit_orbit)return 7;
#endif
#endif
#endif
#endif
#endif
    return 2;
}
inline std::size_t proof_holdings(const Limits& l) noexcept {
    return proof_profile(l)>=6 ? 1326 : proof_profile(l) >= 4 ? 3 : 2;
}
inline std::uint64_t proof_normalizer(const Limits& l) noexcept {
    return proof_profile(l)>=6 ? 1624350 : proof_profile(l) >= 4 ? 82 : 29;
}
#ifdef OPENPOKER_ROLE_PROOF11_EXPANDED
inline constexpr std::array<std::array<p::Hand,3>,2> expanded_holdings{
    std::array{p::Hand{43,48},p::Hand{32,43},p::Hand{1,17}},
    std::array{p::Hand{24,37},p::Hand{16,32},p::Hand{0,32}}
};
inline constexpr std::array<std::array<std::uint64_t,3>,2> expanded_weights{
    std::array<std::uint64_t,3>{1,6,3}, std::array<std::uint64_t,3>{3,8,5}
};
#endif
inline p::DeckDefinition proof_deck([[maybe_unused]] const Limits& l) {
#ifdef OPENPOKER_ROLE_PROOF11_SAMPLED
    if(proof_profile(l)>=5)return p::DeckDefinition::full52();
    if(proof_profile(l)>=3) {
        constexpr std::array<std::uint8_t,11> cards{0,1,16,17,24,32,33,35,37,43,48};
        return p::DeckDefinition::reduced(cards);
    }
#endif
    constexpr std::array<std::uint8_t,9> cards{16,17,24,32,33,35,37,43,48};
    return p::DeckDefinition::reduced(cards);
}
inline bool budgeted([[maybe_unused]] const Limits& l) noexcept {
#ifdef OPENPOKER_ROLE_COLD_BUDGET32
    return l.total_rows!=0;
#else
    return false;
#endif
}
inline std::size_t encounter_bound(const Limits& l,std::size_t epochs) noexcept {
#ifdef OPENPOKER_ROLE_COLD_BUDGET32
    if(budgeted(l))return l.total_encounters;
#endif
    return epochs*l.encounters;
}
struct Forecast {
    e::Limits storage_limits{};
    e::Forecast storage{};
    std::uint64_t own_work=0,extra_history_work=0,work=0;
    std::size_t cache_entries=0,cache_payload_bits=0,entries=0,payload_bits=0;
};
inline void require(bool condition,const char* message) {
    if(!condition)throw std::runtime_error(message);
}
inline std::uint64_t observe_work(std::size_t rows) {return 512+64*std::bit_width(rows+1);}
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
inline constexpr std::uint64_t durable_key_work=4608,durable_key_history_work=2048;
// Keep the prior fresh/terminal protocol closed; only the explicit
// intermediate variant admits the nonexporting successor.
inline constexpr bool durable_training_schedule(std::size_t start,std::size_t epochs,bool terminal_export) noexcept {
#ifdef OPENPOKER_ROLE_DURABLE_INTERMEDIATE_CONTINUATION
    return start==32 && epochs==16 && !terminal_export;
#else
    return (start==0 && epochs==32 && !terminal_export) ||
        (start==32 && epochs==16 && terminal_export);
#endif
}
#endif
inline Forecast forecast(Limits l) {
    const bool resume=l.persistent==PersistentCarrier::compact_resume;
    const bool continuous=l.persistent==PersistentCarrier::compact_continuous;
    const bool extended=resume || continuous;
    const bool five=continuous && l.continuous_epochs==e::role_five_epochs;
    const bool quota=budgeted(l);
    const bool typed=five||quota;
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
    const bool durable=l.durable.enabled;
    if(durable)require(quota && proof_profile(l)==7 &&
        durable_training_schedule(l.durable.absolute_start,l.continuous_epochs,l.durable.terminal_export),
        "role durable exact first/continuation batch contract");
#endif
#ifdef OPENPOKER_ROLE_PROOF11_SAMPLED
    require(l.proof_domain==PhysicalProofDomain::nine ||
        ((proof_profile(l)==3 || proof_profile(l)==4 || proof_profile(l)==5 || proof_profile(l)==6 || proof_profile(l)==7) && quota && l.proof9_quality),
        "role named eleven-card proof requires bounded sampled contract");
#endif
    auto catalog_ceiling=extended?(five?e::role_five_epochs:e::role_continuous_epochs)*e::role_resume_stage_rows:408;
#ifdef OPENPOKER_ROLE_COLD_BUDGET32
    require(quota ? (continuous && (l.continuous_epochs==e::role_budget_epochs
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
        || durable
#endif
        ) && l.proof9_quality &&
        l.proof9_scheduled && l.proof9_leased_catalog && l.proof9_direct_stage && l.proof9_cold_backing &&
        l.omit_zero_families && l.omit_uniform_policies &&
        l.total_rows>=l.rows && l.total_rows<=e::role_budget_rows &&
        l.total_slots>=l.slots && l.total_slots<=e::role_budget_slots &&
        l.total_encounters>=l.encounters && l.total_encounters<=e::role_budget_encounters &&
        l.total_quantized>0 && l.total_quantized<=e::role_budget_quantized && l.total_quantized<=l.total_rows) :
        (!l.total_slots && !l.total_encounters && !l.total_quantized),
        "role bounded cold lifetime quotas");
    if(quota)catalog_ceiling=l.total_rows;
#endif
    require(l.rows && l.rows<=maximum_rows && l.slots>=2 && l.slots<=maximum_slots &&
        l.encounters>=2 && l.encounters<=maximum_encounters && l.catalog_blocks &&
        l.catalog_blocks<=catalog_ceiling &&
        l.holding_count && l.holding_count<=1326 && l.work && l.work<=e::work_cap &&
        l.entries && l.entries<=e::entries_cap && l.payload_bits && l.payload_bits<=e::payload_bits_cap &&
        (l.persistent==PersistentCarrier::canonical || l.persistent==PersistentCarrier::compact || extended) &&
        (l.continuous_epochs==e::role_continuous_epochs || (typed && l.omit_uniform_policies)) &&
        (!l.proof9_quality || (typed && l.holding_count==proof_holdings(l))) &&
        (!l.proof9_scheduled || l.proof9_quality) &&
        (!l.proof9_leased_catalog || l.proof9_scheduled) &&
        (!l.proof9_direct_stage || l.proof9_leased_catalog) &&
        (!l.omit_zero_families || continuous) &&
        (!l.omit_uniform_policies || l.omit_zero_families) &&
        (!extended || (l.rows<=e::role_resume_stage_rows && l.slots<=e::role_resume_stage_slots &&
            l.holding_count==(l.proof9_quality?proof_holdings(l):1326U))),
        "role epoch reduce-only limits");
    Forecast f;auto& s=f.storage_limits;
    s.max_epochs=continuous?l.continuous_epochs:e::epoch_limit;
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
    s.durable=l.durable;
#endif
    s.omit_zero_families=l.omit_zero_families;
    s.omit_uniform_policies=l.omit_uniform_policies;
    if (l.proof9_scheduled) {
        s.scheduled_quantized_rows_per_epoch=std::min(l.rows,e::role_proof9_quantized_rows_per_epoch);
        s.final_only_export=true;
    }
    if (l.proof9_leased_catalog) {
        s.resolve_view_leased=true;s.catalog_max_menu_actions=e::action_limit;
    }
    s.direct_role_stage=l.proof9_direct_stage;
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
    s.cold_backing=l.proof9_cold_backing;
    require(!s.cold_backing || (l.proof9_direct_stage && l.proof9_quality && typed),"role cold backing contract");
#endif
    s.max_stage_rows=l.rows;s.max_stage_slots=l.slots;
    s.max_rows_touched=s.max_epochs*l.rows;s.max_slots_touched=s.max_epochs*l.slots;
    s.policy_reads_per_row=1;s.max_reads=s.max_epochs*l.rows;s.catalog_max_public_blocks=l.catalog_blocks;
    s.catalog_max_holding_count=l.holding_count;
#ifdef OPENPOKER_ROLE_FULL52_UNIFORM
    s.named_full52_uniform=proof_profile(l)>=6;
#endif
    s.max_work=l.work;s.max_entries=l.entries;s.max_payload_bits=l.payload_bits;
#ifdef OPENPOKER_ROLE_COLD_BUDGET32
    if(quota) {
        s.max_rows_touched=l.total_rows;s.max_slots_touched=l.total_slots;
        s.max_reads=l.total_rows;s.budget_quantized_rows=l.total_quantized;
    }
#endif
    if (resume) {
        s.max_restored_rows=e::role_resume_rows;s.max_restored_slots=e::role_resume_slots;
        s.max_rows_touched+=s.max_restored_rows;s.max_slots_touched+=s.max_restored_slots;
    }
    f.storage=e::forecast(s);
    // Per step: begin, every observed role, stage + directory release, two
    // target seals, one raw seal and commit. Exports are separately bounded.
    f.own_work=512+s.max_epochs*(256+l.encounters*observe_work(l.rows)+l.rows*(4096+128)+512+256+256+256);
    // decision_key (32), visible_size (8), visible_board (8), per role visit.
    f.extra_history_work=encounter_bound(l,s.max_epochs)*48;
#ifdef OPENPOKER_ROLE_COLD_BUDGET32
    if(quota)f.own_work=512+s.max_epochs*(256+512+256+256+256)+
        l.total_encounters*observe_work(l.rows)+l.total_rows*(4096+128);
#endif
#ifdef OPENPOKER_ROLE_FULL52_SUIT_ORBIT
    if(proof_profile(l)==7) {
        // Eight carriers per physical world, plus a bounded cache lookup per visit.
        f.own_work+=s.max_epochs*8*4096+encounter_bound(l,s.max_epochs)*64;
        f.extra_history_work+=l.total_rows*288;
    }
#endif
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
    if(durable) {
        f.own_work+=durable_key_work*l.durable.prior_indexed;
        f.extra_history_work+=durable_key_history_work*l.durable.prior_indexed;
    }
#endif
    f.cache_entries=256+64*l.rows;
#ifdef OPENPOKER_ROLE_FULL52_SUIT_ORBIT
    if(proof_profile(l)==7)f.cache_entries+=64;
#endif
    f.cache_payload_bits=64*f.cache_entries+2*(4*630+4*365+425);
    f.work=f.storage.work+f.own_work+f.extra_history_work;
    f.entries=f.storage.entries+f.cache_entries;f.payload_bits=f.storage.payload_bits+f.cache_payload_bits;
    require(f.work<=l.work && f.entries<=l.entries && f.payload_bits<=l.payload_bits,
        "role epoch combined Store/cache/History forecast rejected");
    return f;
}
struct Receipt {
    std::uint64_t own_work=0,encounters=0,frozen_reads=0,cache_hits=0,staged_rows=0,staged_slots=0,commits=0;
    std::size_t peak_cache_rows=0,peak_cache_slots=0;
};
class Store final {
    struct Identity final {};
public:
    class Epoch;
    class Token final {
        friend class Epoch;
        std::shared_ptr<const Identity> owner_;
        std::uint64_t generation_=0;
        Key key_{};
        c::RowId id_{};
        Token(std::shared_ptr<const Identity> owner,std::uint64_t generation,Key key,c::RowId id)
            :owner_(std::move(owner)),generation_(generation),key_(key),id_(id) {}
    public:
        Token()=default;
    };
    struct Row {
        Token token;
        e::FrozenRow descriptor;
        std::span<const std::uint64_t> units;
        std::uint8_t roles=0;
    };
private:
    struct Cached {
        e::FrozenPolicyView view;
        std::size_t source=0;
        std::uint8_t roles=0;
        bool staged=false;
    };
    static_assert(sizeof(Cached)+sizeof(Key)+64<=64*sizeof(std::uint64_t),"role cache node reservation");
    const Limits limits_;
    const Forecast forecast_;
    h::History& history_;
    p::PreparedPublicChance& chance_;
    const std::array<std::size_t,2> hands_;
    const std::shared_ptr<const Identity> identity_;
    e::Store storage_;
    Receipt receipt_{};
    std::uint64_t generation_=0;
    bool active_=false,failed_=false,visiting_=false;
    static Limits admit(c::Catalog& catalog,h::History& history,p::PreparedPublicChance& chance,std::array<std::size_t,2> hands,Limits l) {
        (void)forecast(l);
        require(hands[0] && hands[1] && hands[0]<=l.holding_count && hands[1]<=l.holding_count &&
            !catalog.failed() && catalog.owns_identity(history,hands) && !chance.failed() &&
            chance.purpose()==p::Purpose::joint_tickets_v1 && chance.declared_hand_counts()==hands &&
            ((l.persistent!=PersistentCarrier::compact_resume && l.persistent!=PersistentCarrier::compact_continuous) ||
                hands==std::array<std::size_t,2>{l.holding_count,l.holding_count}) &&
            (!l.proof9_quality || (hands==std::array{proof_holdings(l),proof_holdings(l)} &&
                chance.normalizer_integer()==proof_normalizer(l) && history.supports_deck(proof_deck(l))
#ifdef OPENPOKER_ROLE_FULL52_SAMPLED
                && (proof_profile(l)<5 || chance.is_full52_ticket_deck())
#endif
                )) &&
            catalog.admitted_limits().seen_storage==c::Limits::SeenStorage::eager_bitmap,
            "role epoch same eager Catalog/History/range owner required");
#ifdef OPENPOKER_ROLE_PROOF11_EXPANDED
        if (proof_profile(l) == 4 || proof_profile(l) == 5) {
            for (std::size_t seat = 0; seat < 2; ++seat)
                require(chance.matches_normalized_ticket_range(seat,expanded_holdings[seat],expanded_weights[seat]),
                        "role expanded proof exact ordered weighted range identity");
        }
#endif
#ifdef OPENPOKER_ROLE_FULL52_UNIFORM
        if (proof_profile(l)>=6)for(std::size_t seat=0;seat<2;++seat)
            require(chance.matches_full52_uniform_ticket_range(seat),
                    "role full52 uniform exact ordered weighted range identity");
#endif
        return l;
    }
    void healthy() const {require(!failed_ && !storage_.failed() && !chance_.failed(),"role epoch owner failed closed");}
    void charge(std::uint64_t amount) {
        require(amount<=forecast_.own_work-receipt_.own_work,"role epoch own work exhausted");receipt_.own_work+=amount;
    }
#ifdef OPENPOKER_ROLE_FULL52_SUIT_ORBIT
    static std::array<std::uint8_t,2> holding_cards(std::size_t holding) {
        std::size_t remainder=holding;
        unsigned first=0;
        while(first<51 && remainder>=51-first){remainder-=51-first;++first;}
        require(first<51 && remainder<51-first,"role orbit holding index");
        return {static_cast<std::uint8_t>(first),static_cast<std::uint8_t>(first+1+remainder)};
    }
    static std::pair<std::size_t,std::uint64_t> canonical_carrier(const std::array<std::uint8_t,2>& hand,
            std::size_t visible,const std::array<std::uint8_t,5>& board) {
        require(visible==0 || (visible>=3 && visible<=board.size()),"role orbit visible board extent");
        static constexpr auto permutations=[] {
            std::array<std::array<unsigned,4>,24> result{};
            std::size_t index=0;
            for(unsigned a=0;a<4;++a)
                for(unsigned b=0;b<4;++b) if(b!=a)
                    for(unsigned c=0;c<4;++c) if(c!=a && c!=b)
                        result[index++]={a,b,c,6-a-b-c};
            return result;
        }();
        std::array<std::uint8_t,7> best{};best.fill(255);
        for(const auto& sigma:permutations) {
            auto image=[&](std::uint8_t card){return static_cast<std::uint8_t>(4*(card/4)+sigma[card%4]);};
            std::array<std::uint8_t,7> x{};x[0]=image(hand[0]);x[1]=image(hand[1]);
            if(x[1]<x[0])std::swap(x[0],x[1]);
            for(std::size_t i=0;i<visible;++i)x[2+i]=image(board[i]);
            if(visible)std::sort(x.begin()+2,x.begin()+5);
            if(x<best)best=x;
        }
        const auto a=best[0],b=best[1];
        const std::size_t canonical=static_cast<std::size_t>(a)*(103-a)/2+(b-a-1);
        std::uint64_t bits=0;for(std::size_t i=0;i<visible;++i)bits|=std::uint64_t(best[2+i])<<(6*i);
        return {canonical,bits};
    }
#endif
#if defined(OPENPOKER_ROLE_COLD_DURABLE_TRAINING) && !defined(OPENPOKER_ROLE_PAGED_COLD_TRAINING)
    // The cold owner verified the digest and exact compact record extents.
    // Rebind every authenticated descriptor to this fresh whole-game History
    // without allocating prior Catalog rows or loading a numerical hot policy.
    void validate_restored_shapes() {
        std::size_t count=0;
        storage_.visit_cold_restored_shapes([&](const e::cold::Shape& shape) {
            require(count<limits_.durable.prior_indexed,"role durable restored directory extent");
            charge(durable_key_work);
            const auto cursor=history_.replay_decision_cursor(shape.ordinal);
            const auto info=history_.decision_key(cursor);
            require(info.ordinal==shape.ordinal && info.actor==shape.actor &&
                info.source==shape.source && info.actions==shape.actions,
                "role durable restored history identity");
            const auto hole=holding_cards(shape.holding);
            const auto visible=history_.visible_size(cursor);
            const auto board=history_.visible_board(cursor);
            require(std::none_of(board.begin(),board.begin()+visible,[&](auto card){return card==hole[0] || card==hole[1];}),
                "role durable restored holding blocks a visible card");
            const auto [canonical,bits]=canonical_carrier(hole,visible,board);
            require(canonical==shape.holding && bits==(shape.ordinal&((std::uint64_t{1}<<30)-1)),
                "role durable restored key not canonical joint holding and board representative");
            ++count;
        });
        require(count==limits_.durable.prior_indexed,"role durable complete restored directory");
    }
#endif
    static e::ArithmeticContract arithmetic(PersistentCarrier carrier) {
        switch (carrier) {
        case PersistentCarrier::canonical: return e::ArithmeticContract::weighted_joint_single_pass;
        case PersistentCarrier::compact: return e::ArithmeticContract::weighted_joint_role_compact;
        case PersistentCarrier::compact_resume: return e::ArithmeticContract::weighted_joint_role_resume;
        case PersistentCarrier::compact_continuous: return e::ArithmeticContract::weighted_joint_role_continuous;
        }
        throw std::logic_error("unknown role persistent carrier");
    }
public:
    Store(c::Catalog& catalog,h::History& history,p::PreparedPublicChance& chance,std::array<std::size_t,2> hands,Limits limits={}
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
          ,std::unique_ptr<e::ColdBacking> backing={}
#endif
          )
        :limits_(admit(catalog,history,chance,hands,limits)),forecast_(forecast(limits_)),history_(history),chance_(chance),hands_(hands),
         identity_(std::make_shared<Identity>()),
         storage_(catalog,history,hands,forecast_.storage_limits,arithmetic(limits_.persistent)
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
             ,std::move(backing)
#endif
         ) {
        charge(512);
#ifdef OPENPOKER_ROLE_PAGED_COLD_TRAINING
        storage_.bind_paged_history(durable_key_history_work*limits_.durable.prior_indexed);
#elif defined(OPENPOKER_ROLE_COLD_DURABLE_TRAINING)
        if(limits_.durable.enabled)validate_restored_shapes();
#endif
    }
    Store(const Store&)=delete;Store& operator=(const Store&)=delete;
    [[nodiscard]] bool failed() const {return failed_ || storage_.failed() || chance_.failed();}
    [[nodiscard]] const Receipt& receipt() const {return receipt_;}
#ifdef OPENPOKER_ROLE_COLD_STAGE_TEST_CONTROLS
    e::Store& numeric_stage_test_owner() noexcept {return storage_;}
#endif
    [[nodiscard]] const e::Receipt& storage_receipt() const {return storage_.receipt();}
    [[nodiscard]] const Forecast& admitted_forecast() const {return forecast_;}
    [[nodiscard]] const std::array<std::size_t,2>& declared_hand_counts() const {return hands_;}
    inline void restore_checkpoint(std::span<const unsigned char> image);

    class Epoch final {
        friend class Store;
        Store& owner_;
        const Certificate& certificate_;
        const std::uint64_t generation_;
        e::Store::EpochLease lease_;
        std::map<Key,Cached> cache_;
#ifdef OPENPOKER_ROLE_FULL52_SUIT_ORBIT
        struct Carrier { std::size_t actor=0,visible=0,holding=0; std::uint64_t board_bits=0; };
        static_assert(sizeof(Carrier)*8+sizeof(std::size_t)<=512, "orbit carrier cache byte bound");
        std::array<Carrier,8> carriers_{};
        std::size_t carrier_count_=0;
        std::pair<std::size_t,std::uint64_t> orbit(std::size_t actor,std::size_t holding,std::size_t visible,
                                                   const std::array<std::uint8_t,5>& board) {
            owner_.charge(64);
            for(std::size_t i=0;i<carrier_count_;++i)
                if(carriers_[i].actor==actor && carriers_[i].visible==visible)
                    return {carriers_[i].holding,carriers_[i].board_bits};
            require(carrier_count_<8,"role orbit carrier bound");owner_.charge(4096);
            const auto [canonical,bits]=canonical_carrier(holding_cards(holding),visible,board);
            carriers_[carrier_count_++]={actor,visible,canonical,bits};return {canonical,bits};
        }
#endif
        std::array<std::size_t,2> target_counts_{};
        std::size_t target_=0,encounters_=0,slots_=0,staged_=0;
        bool sealed_=false,closed_=false,enumerated_=false;
        Epoch(Store& owner,const Certificate& certificate)
            :owner_(owner),certificate_(certificate),generation_(owner.generation_),
             lease_(owner.storage_.begin_epoch(e::ProposalLaw::true_joint)) {}
        void check() const {
            owner_.healthy();require(owner_.active_ && !closed_ && generation_==owner_.generation_,"stale role epoch lease");
            certificate_.require_active();
        }
        Row row(const Key& key,const Cached& cached) const {
            return {Token(owner_.identity_,generation_,key,cached.view.id),cached.view.row,cached.view.units,cached.roles};
        }
        void complete() {
            check();require(target_==2 && sealed_ && staged_==cache_.size(),"role epoch incomplete staging");
            lease_=e::Store::EpochLease{};closed_=true;
        }
    public:
        Epoch(const Epoch&)=delete;Epoch& operator=(const Epoch&)=delete;
        Epoch(Epoch&&)=delete;Epoch& operator=(Epoch&&)=delete;
        // Views borrow the existing current Store image, valid only during
        // this callback. Tokens are values but revalidate owner + generation.
        Row observe(h::History::Cursor cursor,std::size_t actor,std::size_t holding) {
            try {
                check();require(!sealed_ && target_<2 && actor<2 && holding==certificate_.holding_indices()[actor],
                    "role epoch actor/selected holding/phase");
                require(encounters_<owner_.limits_.encounters &&
                    owner_.receipt_.encounters<encounter_bound(owner_.limits_,owner_.forecast_.storage_limits.max_epochs),
                    "role epoch role encounter bound");
                owner_.charge(observe_work(owner_.limits_.rows));
                const auto info=owner_.history_.decision_key(cursor);
                const auto visible=owner_.history_.visible_size(cursor);const auto board=owner_.history_.visible_board(cursor);
                require(info.actor==actor && info.actions>=2 && info.actions<=4 && visible<=5 &&
                    std::equal(board.begin(),board.begin()+visible,certificate_.board().begin()),"role epoch certified visible information");
                auto storage_holding=holding;auto storage_cursor=cursor;auto storage_ordinal=info.ordinal;
#ifdef OPENPOKER_ROLE_FULL52_SUIT_ORBIT
                if(proof_profile(owner_.limits_)==7) {
                    const auto [canonical,bits]=orbit(actor,holding,visible,board);
                    storage_holding=canonical;
                    storage_ordinal=(info.ordinal & ~((std::uint64_t{1}<<30)-1)) | bits;
                }
#endif
                const Key key{actor,storage_holding,storage_ordinal};auto found=cache_.find(key);
                if(found==cache_.end()) {
                    require(cache_.size()<owner_.limits_.rows && info.actions<=owner_.limits_.slots-slots_,"role epoch cache row/slot bound");
#ifdef OPENPOKER_ROLE_COLD_BUDGET32
                    if(budgeted(owner_.limits_)) {
                        require(owner_.receipt_.frozen_reads<owner_.limits_.total_rows,"role lifetime row quota");
                        require(owner_.receipt_.staged_slots+slots_+info.actions<=owner_.limits_.total_slots,
                            "role lifetime observed slot quota");
                    }
#endif
#ifdef OPENPOKER_ROLE_FULL52_SUIT_ORBIT
                    if(proof_profile(owner_.limits_)==7)storage_cursor=owner_.history_.decision_cursor(storage_ordinal);
#endif
                    const auto view=lease_.frozen_policy(storage_cursor,actor,storage_holding);
                    require(view.row.actor==actor && view.row.holding_index==storage_holding && view.row.history_ordinal==storage_ordinal &&
                        view.units.size()==info.actions,"role epoch borrowed full row identity");
                    found=cache_.emplace(key,Cached{view,info.source,0,false}).first;
                    slots_+=info.actions;++owner_.receipt_.frozen_reads;
                    owner_.receipt_.peak_cache_rows=std::max(owner_.receipt_.peak_cache_rows,cache_.size());
                    owner_.receipt_.peak_cache_slots=std::max(owner_.receipt_.peak_cache_slots,slots_);
                } else ++owner_.receipt_.cache_hits;
                auto& cached=found->second;const auto bit=static_cast<std::uint8_t>(1U<<target_);
                require(cached.source==info.source && cached.view.units.size()==info.actions && !(cached.roles&bit),
                    "role epoch duplicate role or changed menu");
                cached.roles|=bit;++target_counts_[target_];++encounters_;++owner_.receipt_.encounters;
                return row(key,cached);
            }catch(...){owner_.failed_=true;throw;}
        }
        void finish_target(std::size_t target) {
            try {
                check();require(!sealed_ && target==target_ && target<2 && target_counts_[target],"role epoch target completion order");
                auto root_holding=certificate_.holding_indices()[0];
#ifdef OPENPOKER_ROLE_FULL52_SUIT_ORBIT
                if(proof_profile(owner_.limits_)==7) {
                    bool found_carrier=false;for(std::size_t i=0;i<carrier_count_;++i)
                        if(carriers_[i].actor==0 && carriers_[i].visible==0){root_holding=carriers_[i].holding;found_carrier=true;break;}
                    require(found_carrier,"role orbit certified root carrier");
                }
#endif
                const Key root{0,root_holding,0};const auto found=cache_.find(root);
                require(found!=cache_.end() && (found->second.roles&(1U<<target)),"role epoch target did not visit certified root");
                owner_.charge(256);++target_;
            }catch(...){owner_.failed_=true;throw;}
        }
        void seal() {
            try {
                check();require(target_==2 && !sealed_ && !cache_.empty(),"role epoch both targets required before seal");
                owner_.charge(256+128*cache_.size());
                lease_.seal_raw_walk(cache_.size(),slots_,cache_.size());sealed_=true;
            }catch(...){owner_.failed_=true;throw;}
        }
        template<class Callback> void consume_rows(Callback&& callback) {
            try {
                check();require(sealed_ && !enumerated_,"role epoch row enumeration phase");enumerated_=true;
                for(const auto& [key,cached]:cache_)callback(row(key,cached));
            }catch(...){owner_.failed_=true;throw;}
        }
        void stage(const Token& token,std::span<const Integer> regrets,std::span<const std::uint64_t> averages) {
            try {
                check();require(sealed_ && token.owner_==owner_.identity_ && token.generation_==generation_,"role epoch foreign/stale row token");
                const auto found=cache_.find(token.key_);
                require(found!=cache_.end() && found->second.view.id==token.id_ && !found->second.staged,
                    "role epoch unknown or duplicate stage");
                auto& cached=found->second;const auto k=cached.view.units.size();const auto actor=cached.view.row.actor;
                require(regrets.size()==k && averages.size()==k,"role epoch staged menu");owner_.charge(4096);
                if (owner_.limits_.proof9_direct_stage) {
                    // The facade owns the role and physical visitation
                    // authorizations. The Store is the single numeric owner
                    // of exact centering, checking its own frozen policy.
                    std::array<Integer,4> aa{};
                    for(std::size_t a=0;a<k;++a) {
                        require((cached.roles&(1U<<actor)) || regrets[a]==0,"role epoch unvisited/overbound regret");
                        const auto expected=(cached.roles&(1U<<(1-actor)))?cached.view.units[a]:0;
                        require(averages[a]==expected,"role epoch average differs from authorized frozen units");
                        aa[a]=averages[a];
                    }
                    // Synchronous stage borrows the input span; no extra
                    // regret family copy is needed before the Store owns it.
                    lease_.stage(token.id_,regrets,std::span(aa).first(k),
                        owner_.storage_.average_denominator_value(),owner_.storage_.regret_denominator_value());
                } else {
                    const Integer dr=Integer(1)<<365;Integer dot=0;
                    for(std::size_t a=0;a<k;++a) {
                        require(e::magnitude_bits(regrets[a])<=370 && regrets[a]>=-16*dr && regrets[a]<=16*dr &&
                            ((cached.roles&(1U<<actor)) || regrets[a]==0),"role epoch unvisited/overbound regret");
                        const auto expected=(cached.roles&(1U<<(1-actor)))?cached.view.units[a]:0;
                        require(averages[a]==expected,"role epoch average differs from authorized frozen units");
                        dot+=regrets[a]*cached.view.units[a];require(e::magnitude_bits(dot)<=424,"role epoch regret center intermediate");
                    }
                    require(dot==0,"role epoch regret not centered");
                    std::array<Integer,4> rr{},aa{};
                    for(std::size_t a=0;a<k;++a) {
                        if(owner_.limits_.persistent!=PersistentCarrier::canonical){rr[a]=regrets[a];aa[a]=averages[a];}
                        else {rr[a]=regrets[a]<<260;aa[a]=Integer(averages[a])<<312;}
                    }
                    lease_.stage(token.id_,std::span(rr).first(k),std::span(aa).first(k),
                        owner_.storage_.average_denominator_value(),owner_.storage_.regret_denominator_value());
                }
                cached.staged=true;++staged_;++owner_.receipt_.staged_rows;owner_.receipt_.staged_slots+=k;
            }catch(...){owner_.failed_=true;throw;}
        }
        [[nodiscard]] std::size_t current_target() const {check();return target_;}
        void require_world(const Certificate& certificate) const {
            try {
                check();certificate.require_active();
                require(&certificate==&certificate_,"role epoch foreign active world certificate");
            }catch(...){owner_.failed_=true;throw;}
        }
    };

    template<class Callback> void apply_world(std::uint64_t private_ticket,std::uint64_t board_rank,Callback&& callback) {
        static_assert(std::is_void_v<std::invoke_result_t<Callback,Epoch&,const Certificate&>>,"role epoch callback returns no borrowed state");
        try {
            healthy();require(!active_ && !visiting_ && storage_.committed_epochs()<forecast_.storage_limits.max_epochs &&
                (limits_.persistent!=PersistentCarrier::compact_resume || storage_.receipt().restored_rows),
                "role epoch active/reentrant/lifetime or missing checkpoint");
            charge(256);++generation_;active_=true;
            // The bound chance owner creates the only admissible certificate.
            // Neither the certificate nor a movable lease leaves this callback.
            chance_.with_joint_ticket(private_ticket,board_rank,[&](const Certificate& certificate) {
                certificate.require_active();require(certificate.purpose()==p::Purpose::joint_tickets_v1 &&
                    certificate.declared_hand_counts()==hands_ && history_.supports_deck(certificate.deck()),"role epoch certificate/range/deck binding");
                Epoch epoch(*this,certificate);callback(epoch,certificate);epoch.complete();
            });
            // Publish only after Prepared has also accepted callback completion.
            healthy();
            charge(256);
#ifdef OPENPOKER_ROLE_PHASE_DIAGNOSTICS
            virtual_role_phase_diagnostics::mark(virtual_role_phase_diagnostics::Mark::commit_begin);
#endif
            storage_.commit();++receipt_.commits;active_=false;
#ifdef OPENPOKER_ROLE_PHASE_DIAGNOSTICS
            virtual_role_phase_diagnostics::mark(virtual_role_phase_diagnostics::Mark::commit_end);
#endif
        }catch(...){failed_=true;active_=false;throw;}
    }
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
    [[nodiscard]] const e::cold::Receipt& cold_receipt() const{return storage_.cold_receipt();}
    [[nodiscard]] const e::ColdMetrics& cold_metrics() const{return storage_.cold_metrics();}
#ifdef OPENPOKER_ROLE_PAGED_COLD_TRAINING
    [[nodiscard]] const e::ColdBacking& paged_backing() const noexcept {return storage_.paged_backing();}
    template<class Callback> void visit_committed_cold(Callback&&) {
        failed_=true;
        require(false,"paged role training has no terminal export contract");
    }
#else
#ifdef OPENPOKER_ROLE_COLD_APPEND_LOG
    [[nodiscard]] const e::cold::AppendReceipt& append_receipt() const{return storage_.append_receipt();}
#endif
    template<class Callback> void visit_committed_cold(Callback&& callback) {
        try {
            healthy();require(!active_&&!visiting_,"role cold export while active");charge(256);visiting_=true;
            storage_.visit_committed_cold(std::forward<Callback>(callback));visiting_=false;
        }catch(...){failed_=true;visiting_=false;throw;}
    }
    void finish_cold(){healthy();storage_.finish_cold();}
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
    [[nodiscard]] const e::cold::BatchReceipt& cold_batch_receipt() const{return storage_.cold_batch_receipt();}
    std::pair<e::cold::BatchSnapshot,e::cold::BatchDigest> close_cold_batch() {
        try {
            healthy();
            require(limits_.durable.enabled && !active_ && !visiting_,"role durable batch close contract");
            return storage_.close_cold_batch();
        }catch(...){failed_=true;throw;}
    }
#endif
#endif
#endif
    template<bool ObserveFamilies=false,class Callback> void visit_committed(Callback&& callback) {
        try {
            healthy();require(!active_ && !visiting_,"role epoch export while active");charge(256);visiting_=true;
            storage_.visit_committed<ObserveFamilies>(std::forward<Callback>(callback));visiting_=false;
        }catch(...){failed_=true;visiting_=false;throw;}
    }
};
}
