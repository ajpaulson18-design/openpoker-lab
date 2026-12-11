#pragma once
#if defined(OPENPOKER_ROLE_PAGED_COLD_TRAINING) && (!defined(OPENPOKER_ROLE_COLD_DURABLE_TRAINING) || !defined(OPENPOKER_ROLE_DURABLE_INTERMEDIATE_CONTINUATION))
#error "paged backing requires the named durable intermediate continuation trainer"
#endif
#if defined(OPENPOKER_ROLE_COLD_FRESH_AVERAGE_FAST) && (!defined(OPENPOKER_ROLE_COLD_SEQUENTIAL_REOPEN) || !defined(OPENPOKER_ROLE_COLD_DURABLE_TRAINING))
#error "fresh average Stage requires the named sequential durable trainer"
#endif
#if defined(OPENPOKER_ROLE_COLD_DURABLE_TRAINING) && (!defined(OPENPOKER_ROLE_COLD_STORE_BACKING) || !defined(OPENPOKER_ROLE_COLD_BUDGET32) || !defined(OPENPOKER_ROLE_FULL52_UNIFORM) || !defined(OPENPOKER_ROLE_COLD_DURABLE_BATCH) || !defined(OPENPOKER_ROLE_COLD_SHARED_READS))
#error "durable training requires the named full52 bounded cold carrier"
#endif
// Sparse fixed-Q52 vanilla strategy rows for two sequential PROOF9 epochs.
// This is a component contract, not a trainer or admission for other games.
#include "dyadic_policy.hpp"
#include "virtual_dyadic_history.hpp"
#include "virtual_strategy_catalog.hpp"
#ifdef OPENPOKER_ROLE_STAGE_DIAGNOSTICS
#include "virtual_role_stage_diagnostics.hpp"
#endif
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
#include "virtual_role_cold_rows.hpp"
#ifdef OPENPOKER_ROLE_PAGED_COLD_TRAINING
#include "virtual_role_paged_epoch_backing.hpp"
#endif
#ifdef OPENPOKER_ROLE_COLD_LIMB_KERNEL
#include "virtual_role_cold_limb_codec.hpp"
#endif
#endif
#include <algorithm>
#include <array>
#include <bit>
#include <cstddef>
#include <cstdint>
#include <iterator>
#include <limits>
#include <map>
#include <memory>
#include <span>
#include <stdexcept>
#include <string>
#include <string_view>
#include <type_traits>
#include <utility>
#include <vector>

namespace openpoker::virtual_sparse_strategy_epoch {
namespace policy = dyadic_policy;
namespace history = virtual_dyadic_history;
namespace catalog = virtual_strategy_catalog;
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
namespace cold = virtual_role_cold_rows;
#ifdef OPENPOKER_ROLE_PAGED_COLD_TRAINING
using ColdBacking = virtual_role_paged_epoch_backing::Owner;
#else
using ColdBacking = cold::Owner;
#endif
#endif
using Integer = policy::Integer;
using RowId = catalog::RowId;
using History = history::History;
using Catalog = catalog::Catalog;
using Cursor = History::Cursor;
inline constexpr std::uint64_t grid = policy::grid_units;
inline constexpr std::size_t action_limit = 4;
inline constexpr std::size_t epoch_limit = 2;
inline constexpr std::size_t role_continuous_epochs = 4;
inline constexpr std::size_t role_five_epochs = 5;
#ifdef OPENPOKER_ROLE_COLD_BUDGET32
#ifdef OPENPOKER_ROLE_PROOF11_T56
inline constexpr std::size_t role_budget_epochs=56;
#else
inline constexpr std::size_t role_budget_epochs=32;
#endif
inline constexpr std::size_t role_budget_rows=1600,role_budget_slots=4200,
    role_budget_encounters=1800,role_budget_quantized=640;
#endif
inline constexpr std::size_t legacy_slot_ceiling = 2'564;
inline constexpr std::size_t role_resume_stage_rows = 203, role_resume_stage_slots = 546;
inline constexpr std::size_t role_resume_rows = epoch_limit * role_resume_stage_rows;
inline constexpr std::size_t role_resume_slots = epoch_limit * role_resume_stage_slots;
inline constexpr std::uint64_t role_restore_history_row_work = 1800;
inline const Integer regret_denominator = Integer(580) << 625;
inline const Integer average_denominator = Integer(580) << 364;
inline constexpr std::uint64_t work_cap = 75'000'000;
inline constexpr std::size_t entries_cap = 2'000'000;
inline constexpr std::size_t payload_bits_cap = std::size_t{1} << 30;

enum class ErrorKind { invalid_limits, owner_mismatch, failed_owner, active_lease,
                       lease_generation, incomplete_walk, row_or_menu, duplicate_stage,
                       epoch_limit, arithmetic, resource_limit, quantizer };
enum class ArithmeticContract { uniform_public_proof9, true_joint_proof9, weighted_joint_fixed_tree,
                                weighted_joint_single_pass, weighted_joint_role_compact, weighted_joint_role_resume,
                                weighted_joint_role_continuous };
enum class ProposalLaw { uniform_public, weighted_river, true_joint };
class Error final : public std::runtime_error {
    ErrorKind kind_;
public:
    Error(ErrorKind kind, const char* message) : std::runtime_error(message), kind_(kind) {}
    [[nodiscard]] ErrorKind kind() const noexcept { return kind_; }
};

#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
// Transition/visit limits remain local. The durable backing retains an
// independently admitted persistent census at the absolute ticket address.
struct DurableBatchLimits {
    bool enabled=false;
    std::size_t absolute_start=0,persistent_rows=0,persistent_slots=0;
    std::size_t prior_indexed=0,prior_live=0,prior_slots=0;
    std::uint64_t prior_extent=0;
    bool terminal_export=false;
    bool operator==(const DurableBatchLimits&) const=default;
};
#endif
struct Limits {
    std::size_t max_rows_touched = 1'060;       // cumulative across the admitted transitions
    std::size_t max_slots_touched = legacy_slot_ceiling;
    std::size_t max_stage_rows = 530;           // per transition
    std::size_t max_stage_slots = 1'282;
    std::uint64_t max_reads = 2'136;            // two policy reads per row plus controls
    std::size_t catalog_max_public_blocks = 24'420;
    std::uint64_t max_work = work_cap;
    std::size_t max_entries = entries_cap;
    std::size_t max_payload_bits = payload_bits_cap;
    std::size_t max_epochs = epoch_limit;
    // Borrowed Catalog bitmap cost, not a numerical row allocation.
    std::size_t catalog_max_holding_count = 2;
    std::size_t policy_reads_per_row = 2;
    catalog::Limits::SeenStorage catalog_seen_storage = catalog::Limits::SeenStorage::eager_bitmap;
    std::size_t max_restored_rows = 0;
    std::size_t max_restored_slots = 0;
    bool omit_zero_families = false;
    bool omit_uniform_policies = false;
    // Optional fixed role contract: only a final image export, and a
    // separately bounded number of regret-producing rows each epoch.
    std::size_t scheduled_quantized_rows_per_epoch = 0;
    bool final_only_export = false;
    bool resolve_view_leased = false;
    bool direct_role_stage = false;
    std::size_t catalog_max_menu_actions = catalog::maximum_actions;
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
    bool cold_backing=false;
#endif
#ifdef OPENPOKER_ROLE_COLD_BUDGET32
    std::size_t budget_quantized_rows=0;
#endif
#ifdef OPENPOKER_ROLE_FULL52_UNIFORM
    bool named_full52_uniform=false;
#endif
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
    DurableBatchLimits durable{};
#endif
};
inline bool budgeted([[maybe_unused]] const Limits& l) noexcept {
#ifdef OPENPOKER_ROLE_COLD_BUDGET32
    return l.budget_quantized_rows!=0;
#else
    return false;
#endif
}
inline bool durable_batch([[maybe_unused]] const Limits& l) noexcept {
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
    return l.durable.enabled;
#else
    return false;
#endif
}
inline std::size_t persistent_row_limit(const Limits& l) noexcept {
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
    if(durable_batch(l))return l.durable.persistent_rows;
#endif
    return l.max_rows_touched;
}
inline std::size_t persistent_slot_limit(const Limits& l) noexcept {
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
    if(durable_batch(l))return l.durable.persistent_slots;
#endif
    return l.max_slots_touched;
}
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
inline cold::Limits cold_limits(const Limits& l) {
    auto export_mask=std::uint64_t{1}<<(l.max_epochs-1);
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
    if(durable_batch(l) && !l.durable.terminal_export)export_mask=0;
#endif
    return {l.max_epochs,persistent_row_limit(l),l.max_stage_rows,export_mask,1
#ifdef OPENPOKER_ROLE_COLD_APPEND_LOG
        ,true
#endif
#ifdef OPENPOKER_ROLE_COLD_BUDGET32
        ,budgeted(l)?l.max_rows_touched:0
#endif
        ,l.catalog_max_holding_count
#ifdef OPENPOKER_ROLE_COLD_COMPACT_APPEND
        ,budgeted(l) && (l.catalog_max_holding_count==3
#ifdef OPENPOKER_ROLE_FULL52_UNIFORM
            || l.named_full52_uniform
#endif
        )
#endif
#ifdef OPENPOKER_ROLE_COLD_SHARED_READS
        ,budgeted(l) && (l.catalog_max_holding_count==3
#ifdef OPENPOKER_ROLE_FULL52_UNIFORM
            || l.named_full52_uniform
#endif
        )
#endif
#ifdef OPENPOKER_ROLE_FULL52_UNIFORM
        ,l.named_full52_uniform
#endif
    };
}
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
inline cold::BatchPlan cold_plan(const Limits& l) {
    return {l.durable.absolute_start,l.max_epochs,l.max_rows_touched};
}
#endif
inline constexpr std::size_t cold_cache_node_bytes=512;
inline constexpr std::uint64_t cold_policy_work=128,cold_codec_work=4096;
struct ColdMetrics {
    std::uint64_t peak_cached_records=0,peak_cached_present=0,peak_cache_bytes=0,codec_work=0;
};
#endif

struct TypedCells {
    std::size_t regrets=0, averages=0, policies=0;
    [[nodiscard]] constexpr bool fits(const TypedCells& limit) const {
        return regrets<=limit.regrets && averages<=limit.averages && policies<=limit.policies;
    }
    [[nodiscard]] constexpr TypedCells operator+(const TypedCells& x) const {
        return {regrets+x.regrets,averages+x.averages,policies+x.policies};
    }
    [[nodiscard]] constexpr TypedCells operator-(const TypedCells& x) const {
        return {regrets-x.regrets,averages-x.averages,policies-x.policies};
    }
    void include_peak(const TypedCells& x) {
        regrets=std::max(regrets,x.regrets);averages=std::max(averages,x.averages);policies=std::max(policies,x.policies);
    }
};
// Independent maxima on the fixed 1,105-occurrence public source. The
// policy bound follows from nonuniform policy requiring a regret family.
inline constexpr TypedCells role_world_growth{198,352,198};
inline constexpr TypedCells role_five_committed{5*198,5*352,5*198};
inline constexpr TypedCells role_five_resident{9*198,9*352,9*198};
static_assert(role_five_resident.fits({2*legacy_slot_ceiling,2*legacy_slot_ceiling,2*legacy_slot_ceiling}));
inline constexpr std::uint64_t typed_stage_work=256, typed_commit_row_work=128;
inline constexpr std::size_t role_proof9_quantized_rows_per_epoch=76;

struct Forecast {
    std::uint64_t constructor_work = 0;
    std::uint64_t lease_work = 0;
    std::uint64_t read_work = 0;
    std::uint64_t stage_work = 0;
    std::uint64_t commit_work = 0;
    std::uint64_t enumeration_work = 0;
    std::uint64_t export_work = 0;
    std::uint64_t quantizer_work = 0;
    std::uint64_t catalog_read_work = 0; // billed by Catalog
    std::uint64_t history_read_work = 0; // billed by History
    std::uint64_t own_work = 0;
    std::uint64_t component_work = 0; // Store + Quantizer; do not double-count borrowed owners
    std::uint64_t work = 0;
    std::size_t entries = 0;
    std::size_t payload_bits = 0;
    std::uint64_t max_quantized_rows = 0;
    std::uint64_t restore_work = 0;
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
    cold::Forecast backing{};
    std::uint64_t codec_work=0,backing_bytes=0;
#endif
};

struct Receipt {
    std::uint64_t work = 0;
    std::uint64_t reads = 0;
    std::uint64_t staged_rows = 0;
    std::uint64_t staged_slots = 0;
    std::uint64_t commits = 0;
    std::uint64_t quantizer_work = 0;
    std::uint64_t quantized_rows = 0;
    std::uint64_t export_calls = 0;
    std::uint64_t export_rows = 0;
    std::uint64_t export_slots = 0;
    std::size_t current_rows = 0;
    std::size_t pending_rows = 0;
    std::size_t current_slots = 0;
    std::size_t pending_slots = 0;
    std::size_t peak_payload_bits = 0;
    std::size_t restored_rows = 0;
    std::size_t restored_slots = 0;
    std::uint64_t restore_work = 0;
    TypedCells committed_cells;
    TypedCells requested_peak_cells;
#ifdef OPENPOKER_ROLE_COLD_FRESH_AVERAGE_FAST
    std::uint64_t fresh_average_rows=0,fresh_average_slots=0,fresh_average_payload=0;
#endif
};

inline std::size_t magnitude_bits(const Integer& value) {
    const auto& backend = value.backend();
    const auto count = backend.size();
    using Limb = std::remove_cvref_t<decltype(backend.limbs()[0])>;
    constexpr auto limb_bits = std::numeric_limits<Limb>::digits;
    return count ? limb_bits * (count - 1) + std::bit_width(backend.limbs()[count - 1]) : 0;
}
inline constexpr std::uint64_t words(std::size_t bits) { return (bits + 63) / 64; }
inline constexpr std::uint64_t copy_cost(std::size_t bits) { return 1 + 2 * words(bits); }
inline constexpr std::uint64_t add_cost(std::size_t bits) { return 2 + 3 * words(bits); }
inline constexpr std::uint64_t multiply_cost(std::size_t a, std::size_t b) {
    return 2 + 2 * (words(a) + words(b)) + words(a) * words(b);
}
inline constexpr std::uint64_t stage_slot_work() {
    return 48 + copy_cost(649) + add_cost(649) + multiply_cost(383, 317) + add_cost(382) + 64 +
        multiply_cost(648,53) + add_cost(703) + 2*multiply_cost(383,53) +
        add_cost(383) + 2*copy_cost(436) + 32;
}
inline constexpr std::uint64_t omit_zero_families_work(std::size_t actions) {
    return 128 + 32 * actions;
}
inline constexpr std::uint64_t omit_uniform_policies_work(std::size_t actions) {
    return 128 + 16 * actions;
}
inline constexpr std::uint64_t row_map_work(std::size_t rows) {
    return 128 + 32 * std::bit_width(rows + 1);
}
inline constexpr std::uint64_t restore_row_work(std::size_t rows) {
    return 512 + row_map_work(rows);
}
inline constexpr std::size_t cumulative_exports(std::size_t epochs) {
    return epochs*(epochs+1)/2;
}

inline std::vector<std::uint64_t> uniform_units(std::size_t count) {
    if (!count || count > action_limit) throw Error(ErrorKind::row_or_menu, "sparse row action count");
    std::vector<std::uint64_t> result(count);
    const auto base = grid / count;
    const auto remainder = grid % count;
    for (std::size_t i = 0; i < count; ++i) result[i] = base + (i < remainder ? 1 : 0);
    return result;
}

inline Forecast forecast(const Limits& limits) {
    const bool five=limits.max_epochs==role_five_epochs;
    const bool quota=budgeted(limits);
    const bool typed=five||quota;
    [[maybe_unused]] const bool cold_dimensions=limits.catalog_max_holding_count==2
#ifdef OPENPOKER_ROLE_PROOF11_EXPANDED
        || (quota && limits.catalog_max_holding_count==3)
#ifdef OPENPOKER_ROLE_FULL52_UNIFORM
        || (quota && limits.named_full52_uniform && limits.catalog_max_holding_count==1326)
#endif
#endif
        ;
#ifdef OPENPOKER_ROLE_FULL52_UNIFORM
    if(limits.named_full52_uniform && (!quota || limits.catalog_max_holding_count!=1326))
        throw Error(ErrorKind::invalid_limits,"full52 uniform named cold dimensions");
#endif
    const bool scheduled=limits.final_only_export;
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
    if(durable_batch(limits)) {
        const auto& d=limits.durable;
        if(!quota || !limits.named_full52_uniform || !limits.cold_backing || !scheduled ||
            !limits.max_epochs || limits.max_epochs>32 || d.absolute_start>63 ||
            limits.max_epochs>63-d.absolute_start ||
            !d.persistent_rows || d.persistent_rows>role_budget_rows ||
            !d.persistent_slots || d.persistent_slots>role_budget_slots ||
            d.prior_indexed>d.persistent_rows || d.prior_live>d.prior_indexed ||
            d.prior_slots>d.persistent_slots || d.prior_slots<2*d.prior_live ||
            d.prior_slots>4*d.prior_live || d.prior_extent>8*1024*1024 ||
            d.prior_extent<d.prior_live*cold::compact::minimum ||
            limits.max_stage_rows>d.persistent_rows || limits.max_stage_slots>d.persistent_slots ||
            (!d.absolute_start && (d.prior_indexed || d.prior_live || d.prior_slots || d.prior_extent)))
            throw Error(ErrorKind::invalid_limits,"invalid durable cold batch absolute or persistent limits");
    } else if(limits.durable!=DurableBatchLimits{})
        throw Error(ErrorKind::invalid_limits,"disabled durable batch carries predecessor state");
#endif
    std::size_t row_ceiling=1060,slot_ceiling=five?role_five_epochs*role_resume_stage_slots:legacy_slot_ceiling;
#ifdef OPENPOKER_ROLE_COLD_BUDGET32
    if(quota) {
        if((limits.max_epochs!=role_budget_epochs && !durable_batch(limits)) || !limits.cold_backing || !scheduled ||
            !limits.direct_role_stage || !limits.resolve_view_leased || !limits.omit_uniform_policies ||
            !cold_dimensions || limits.max_restored_rows || limits.max_restored_slots ||
            limits.max_reads!=limits.max_rows_touched || limits.max_stage_rows>limits.max_rows_touched ||
            limits.max_stage_slots>limits.max_slots_touched || limits.budget_quantized_rows>role_budget_quantized ||
            limits.budget_quantized_rows>limits.max_rows_touched ||
            limits.budget_quantized_rows>limits.max_epochs*limits.scheduled_quantized_rows_per_epoch)
            throw Error(ErrorKind::invalid_limits,"invalid bounded cold lifetime");
        row_ceiling=role_budget_rows;slot_ceiling=role_budget_slots;
    }
#endif
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
    if(limits.cold_backing && (!typed || !scheduled || !limits.direct_role_stage ||
        !limits.resolve_view_leased || !cold_dimensions || !limits.omit_uniform_policies))
        throw Error(ErrorKind::invalid_limits,"cold backing limited to exact scheduled proof9 role contract");
#endif
    if ((limits.direct_role_stage && !limits.resolve_view_leased) ||
        (limits.resolve_view_leased ? (!scheduled || limits.catalog_max_menu_actions!=action_limit) :
            limits.catalog_max_menu_actions!=catalog::maximum_actions) ||
        (scheduled!=(limits.scheduled_quantized_rows_per_epoch!=0)) ||
        (scheduled && (!typed || limits.policy_reads_per_row!=1 ||
            limits.scheduled_quantized_rows_per_epoch>role_proof9_quantized_rows_per_epoch ||
            limits.scheduled_quantized_rows_per_epoch>limits.max_stage_rows)) ||
        (limits.max_epochs != epoch_limit && limits.max_epochs != role_continuous_epochs && !typed) ||
        (typed && (!limits.omit_uniform_policies || limits.max_restored_rows ||
            limits.max_stage_rows>role_resume_stage_rows || limits.max_stage_slots>role_resume_stage_slots)) ||
        !limits.max_rows_touched ||
        limits.max_rows_touched > row_ceiling || !limits.max_slots_touched ||
        limits.max_slots_touched > slot_ceiling ||
        !limits.max_stage_rows || limits.max_stage_rows > 530 ||
        !limits.max_stage_slots || limits.max_stage_slots > 1'282 ||
        limits.max_restored_rows > role_resume_rows || limits.max_restored_slots > role_resume_slots ||
        ((!limits.max_restored_rows) != (!limits.max_restored_slots)) ||
        (limits.omit_uniform_policies && !limits.omit_zero_families) ||
        (!quota && (limits.max_epochs * limits.max_stage_rows + limits.max_restored_rows > limits.max_rows_touched ||
            limits.max_epochs * limits.max_stage_slots + limits.max_restored_slots > limits.max_slots_touched)) ||
        (limits.policy_reads_per_row!=1 && limits.policy_reads_per_row!=2) ||
        (limits.catalog_seen_storage!=catalog::Limits::SeenStorage::eager_bitmap &&
         limits.catalog_seen_storage!=catalog::Limits::SeenStorage::first_holding_inline) ||
        limits.max_reads < limits.policy_reads_per_row * (limits.max_rows_touched - limits.max_restored_rows) ||
        limits.max_reads > 2'136 ||
        !limits.catalog_max_public_blocks || limits.catalog_max_public_blocks > 24'420 ||
        !limits.max_work || limits.max_work > work_cap || !limits.max_entries || limits.max_entries > entries_cap ||
        !limits.max_payload_bits || limits.max_payload_bits > payload_bits_cap ||
        !limits.catalog_max_holding_count || limits.catalog_max_holding_count > catalog::maximum_holding_count)
        throw Error(ErrorKind::invalid_limits, "invalid sparse strategy epoch limits");
    Forecast f;
    f.constructor_work = 2'048;
    f.lease_work = limits.max_epochs * 128;
    const auto map_work = row_map_work(limits.max_rows_touched);
    f.read_work = limits.max_reads * (160 + 32 * action_limit + 2 * map_work) +
        limits.max_epochs * limits.max_stage_rows * 128; // sealed lease-directory release
    f.stage_work = limits.max_epochs * (1'024 + limits.max_stage_rows *
        (512 + 2 * row_map_work(limits.max_stage_rows) +
         2 * row_map_work(limits.max_rows_touched) + action_limit * stage_slot_work() +
         (limits.omit_zero_families ? omit_zero_families_work(action_limit) : 0) +
         (limits.omit_uniform_policies ? omit_uniform_policies_work(action_limit) : 0) +
         (five ? typed_stage_work : 0)));
    f.commit_work = limits.max_epochs * (2'048 + limits.max_stage_rows *
        (256 + row_map_work(limits.max_rows_touched) + 32 * action_limit + 256 + (five ? typed_commit_row_work : 0)));
    f.enumeration_work = limits.max_epochs * limits.max_stage_rows *
        (256 + row_map_work(limits.max_stage_rows));
    const auto export_calls=scheduled?std::size_t{1}:limits.max_epochs;
    const auto export_factor=scheduled?limits.max_epochs:cumulative_exports(limits.max_epochs);
    f.export_work = 128 * export_calls +
        (export_factor * limits.max_stage_rows + export_calls * limits.max_restored_rows) *
        (256 + action_limit * (copy_cost(649) + copy_cost(382) + 8));
    f.max_quantized_rows = limits.max_epochs * (scheduled?limits.scheduled_quantized_rows_per_epoch:
        limits.max_stage_rows) + limits.max_restored_rows;
#ifdef OPENPOKER_ROLE_COLD_BUDGET32
    if(quota) {
        // The same per-operation charges, summed over separately enforced
        // cumulative counts rather than the product of per-world maxima.
        const auto n=limits.max_rows_touched,k=limits.max_slots_touched,t=limits.max_epochs;
        f.read_work=limits.max_reads*(160+32*action_limit+2*map_work)+128*n;
        f.stage_work=t*1024+n*(512+2*row_map_work(limits.max_stage_rows)+2*map_work+128+128+typed_stage_work)+
            k*(stage_slot_work()+32+16);
        f.commit_work=t*2048+n*(256+map_work+32*action_limit+256+typed_commit_row_work);
        f.enumeration_work=n*(256+row_map_work(limits.max_stage_rows));
        f.export_work=128+256*n+k*(copy_cost(649)+copy_cost(382)+8);
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
        if(durable_batch(limits)) {
            const auto& d=limits.durable;
            const auto export_rows=std::min(d.persistent_rows,d.prior_live+n);
            const auto export_slots=std::min(d.persistent_slots,d.prior_slots+k);
            f.export_work=d.terminal_export?128+256*export_rows+
                export_slots*(copy_cost(649)+copy_cost(382)+8):0;
        }
#endif
        f.max_quantized_rows=limits.budget_quantized_rows;
    }
#endif
    if (limits.max_restored_rows) {
        const auto bytes = 56 + 40 * limits.max_restored_rows + 64 * limits.max_restored_slots;
        f.restore_work = 1024 + 8 * bytes +
            limits.max_restored_rows * (256 + restore_row_work(limits.max_restored_rows)) +
            512 * limits.max_restored_slots;
    }
    // Legacy/separate worst case at 649-bit R, 701-bit scaled weights,
    // four positives: 11,200 wide-kernel units plus 320 setup/LSB scans.
    f.quantizer_work = f.max_quantized_rows * 12'000;
#ifdef OPENPOKER_ROLE_COLD_FRESH_AVERAGE_FAST
    if(durable_batch(limits))f.stage_work+=128*limits.max_rows_touched;
#endif
    if (f.constructor_work > std::numeric_limits<std::uint64_t>::max() - f.lease_work ||
        f.constructor_work + f.lease_work > std::numeric_limits<std::uint64_t>::max() - f.read_work ||
        f.constructor_work + f.lease_work + f.read_work > std::numeric_limits<std::uint64_t>::max() - f.stage_work ||
        f.constructor_work + f.lease_work + f.read_work + f.stage_work > std::numeric_limits<std::uint64_t>::max() - f.commit_work ||
        f.constructor_work + f.lease_work + f.read_work + f.stage_work + f.commit_work > std::numeric_limits<std::uint64_t>::max() - f.enumeration_work ||
        f.constructor_work + f.lease_work + f.read_work + f.stage_work + f.commit_work + f.enumeration_work > std::numeric_limits<std::uint64_t>::max() - f.export_work ||
        f.constructor_work + f.lease_work + f.read_work + f.stage_work + f.commit_work + f.enumeration_work + f.export_work >
            std::numeric_limits<std::uint64_t>::max() - f.quantizer_work)
        throw Error(ErrorKind::invalid_limits, "sparse strategy forecast overflow");
    f.own_work = f.constructor_work + f.lease_work + f.read_work + f.stage_work +
        f.commit_work + f.enumeration_work + f.export_work + f.restore_work;
    const auto catalog_map_steps = std::bit_width(limits.catalog_max_public_blocks + 1);
    const auto catalog_access = 512 + 256 * limits.catalog_max_menu_actions + 32 * catalog_map_steps +
        8 * ((limits.catalog_max_holding_count + 63) / 64) +
        (limits.catalog_seen_storage==catalog::Limits::SeenStorage::first_holding_inline?32:0)+
        (limits.resolve_view_leased?64:0);
    const auto catalog_calls=limits.resolve_view_leased?limits.max_reads:
        limits.max_reads*2+limits.max_epochs*limits.max_stage_rows+2*limits.max_restored_rows;
    f.catalog_read_work = catalog_calls * catalog_access;
    // resolve + view per policy read, and one validating view per staged row.
    // History decision key/actions, Catalog's full history identity, and the
    // first-block menu revalidation path, for every supported policy read.
    f.history_read_work = limits.max_reads *
        (32 + 24 + 16 * action_limit + 48 + 32 + 24 + 16 * action_limit) +
        role_restore_history_row_work * limits.max_restored_rows;
    f.component_work = f.own_work + f.quantizer_work;
    f.work = f.own_work + f.quantizer_work + f.catalog_read_work + f.history_read_work;
    const auto logical_rows=persistent_row_limit(limits),logical_slots=persistent_slot_limit(limits);
    f.entries = 256 + 48 * logical_rows + 16 * logical_slots + 2'048;
    f.payload_bits = 2 * (quota?logical_slots:std::min(logical_slots,legacy_slot_ceiling)) * (649 + 382 + 64) +
        2 * logical_rows * 2'048 + 64 * 64'000;
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
    if(limits.cold_backing) {
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
        if(durable_batch(limits)) {
            const auto& d=limits.durable;
            f.backing=cold::Owner::forecast_batch(cold_limits(limits),cold_plan(limits),d.prior_extent,
                d.prior_indexed,d.prior_live,d.absolute_start==0);
        }else
#endif
        f.backing=cold::forecast(cold_limits(limits));
        f.codec_work=limits.max_reads*cold_policy_work+
            2*(quota?limits.max_rows_touched:limits.max_stage_rows*limits.max_epochs)*cold_codec_work;
        f.backing_bytes=f.backing.metadata_bytes+f.backing.numeric_bytes+
            cold_cache_node_bytes*limits.max_stage_rows+8192;
        f.own_work+=f.codec_work;
        f.component_work+=f.codec_work+f.backing.work;
        f.work+=f.codec_work+f.backing.work;
        f.entries+=(f.backing_bytes+7)/8;
        f.payload_bits+=8*f.backing_bytes;
    }
#endif
    if (f.work > limits.max_work || f.entries > limits.max_entries || f.payload_bits > limits.max_payload_bits)
        throw Error(ErrorKind::invalid_limits, "sparse strategy forecast exceeds its admitted component caps");
    return f;
}

struct FrozenRow {
    std::uint64_t actor = 0;
    std::uint64_t holding_index = 0;
    std::uint64_t history_ordinal = 0;
    std::uint64_t offset = 0; // sentinel only; sparse identity is RowId/full ordinal
    std::span<const std::string> actions;
};
struct FrozenPolicyView {
    RowId id;
    FrozenRow row;
    std::span<const std::uint64_t> units;
};

struct FamilyStorage {
    std::size_t regret_slots = 0;
    std::size_t average_slots = 0;
    std::size_t regret_capacity = 0;
    std::size_t average_capacity = 0;
    std::size_t policy_slots = 0;
    std::size_t policy_capacity = 0;
};

class Store final {
public:
    class EpochLease;
private:
    using DefaultPolicyTable = std::array<std::array<std::uint64_t, action_limit>, action_limit + 1>;
    // Exact-size owning arrays keep row allocations predictable. Replacement
    // of an existing row family reuses its allocation at the same menu width.
    template<class T>
    class MenuArray {
        std::unique_ptr<T[]> values_;
        std::size_t size_=0;
    public:
        MenuArray() = default;
        MenuArray(const MenuArray& x) {assign(x.begin(),x.end());}
        MenuArray(MenuArray&& x) noexcept {swap(x);}
        [[nodiscard]] std::size_t size() const noexcept {return size_;}
        [[nodiscard]] std::size_t capacity() const noexcept {return size_;}
        [[nodiscard]] bool empty() const noexcept {return size_==0;}
        [[nodiscard]] std::span<const T> view() const noexcept {return {values_.get(),size_};}
        auto begin() const noexcept {return view().begin();}
        auto end() const noexcept {return view().end();}
        T& operator[](std::size_t i) noexcept {return values_[i];}
        void swap(MenuArray& x) noexcept {
            values_.swap(x.values_);std::swap(size_,x.size_);
        }
        void clear() noexcept {values_.reset();size_=0;}
        void resize(std::size_t size) {
            if (size==size_) return;
            if (size_ || !size || size>action_limit)
                throw Error(ErrorKind::row_or_menu,"strategy row family allocation outside fixed menu");
            values_=std::make_unique<T[]>(size);size_=size;
        }
        template<class Iterator>
        void assign(Iterator first,Iterator last) {
            if (first==last) {clear();return;}
            const auto n=std::distance(first,last);
            if (n<=0 || static_cast<std::size_t>(n)>action_limit)
                throw Error(ErrorKind::row_or_menu,"strategy row family source outside fixed menu");
            resize(static_cast<std::size_t>(n));
            std::copy(first,last,values_.get());
        }
    };

    struct Entry {
        MenuArray<Integer> regrets;
        MenuArray<Integer> averages;
        MenuArray<std::uint64_t> units;
        std::size_t payload_bits = 0;
        [[nodiscard]] std::size_t actions() const noexcept {
            if (!units.empty()) return units.size();
            return !regrets.empty() ? regrets.size() : averages.size();
        }
        [[nodiscard]] TypedCells cells() const noexcept {return {regrets.size(),averages.size(),units.size()};}
        void swap(Entry& other) noexcept {
            regrets.swap(other.regrets); averages.swap(other.averages); units.swap(other.units);
            std::swap(payload_bits, other.payload_bits);
        }
    };
    struct Seen {
        std::size_t actions = 0;
        std::uint8_t reads = 0;
#ifdef OPENPOKER_ROLE_COLD_STAGE_LEASE_MARK
        bool staged = false;
#endif
    };
#ifdef OPENPOKER_ROLE_COLD_STAGE_LEASE_MARK
    // The marker occupies existing descriptor padding, not another node.
    static_assert(sizeof(Seen)<=2*sizeof(std::size_t));
#endif
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
    struct ColdObserved : Seen {
        cold::Shape shape{};
        std::optional<cold::Record> record;
        std::array<std::uint64_t,action_limit> units{};
    };
    using Observed=ColdObserved;
    static_assert(sizeof(RowId)+sizeof(Observed)+64<=cold_cache_node_bytes);
    struct ColdProjection {std::size_t rows=0,slots=0,payload=0;TypedCells cells{};};
    std::unique_ptr<ColdBacking> cold_;
    ColdProjection cold_projection_{};
    ColdMetrics cold_metrics_{};
    std::size_t cold_pending_rows_=0;
    std::uint64_t cold_epoch_hits_=0;
    void charge_codec(std::uint64_t n) {
        charge(n);
        cold_metrics_.codec_work+=n;
        if(cold_metrics_.codec_work>forecast_.codec_work)
            reject(ErrorKind::resource_limit,"cold row codec work exhausted");
    }
#else
    using Observed=Seen;
#endif
    Limits limits_;
    Forecast forecast_;
    const ArithmeticContract arithmetic_;
    History* history_;
    Catalog* catalog_;
    std::array<std::size_t, 2> hand_counts_;
    policy::Quantizer quantizer_;
    std::map<RowId, Entry> current_;
    std::map<RowId, Entry> pending_;
    std::map<RowId, Seen> staged_ids_;
    DefaultPolicyTable uniform_defaults_{};
    Receipt receipt_{};
    std::uint64_t generation_ = 0;
    std::size_t committed_epochs_ = 0;
    std::size_t last_exported_epoch_ = 0;
    std::size_t epoch_stage_rows_ = 0;
    std::size_t epoch_stage_slots_ = 0;
    std::size_t epoch_quantized_rows_ = 0;
    std::size_t current_payload_bits_ = 0;
    std::size_t pending_payload_bits_ = 0;
    std::size_t current_slots_ = 0;
    std::size_t pending_slots_ = 0;
    TypedCells pending_cells_;
    TypedCells epoch_growth_;
    bool active_ = false;
    bool visitor_active_ = false;
    bool pending_ready_ = false;
    bool poisoned_ = false;

    static ArithmeticContract admit_arithmetic(ArithmeticContract arithmetic,const Limits& limits) {
        if (arithmetic!=ArithmeticContract::uniform_public_proof9 &&
            arithmetic!=ArithmeticContract::true_joint_proof9 &&
            arithmetic!=ArithmeticContract::weighted_joint_fixed_tree &&
            arithmetic!=ArithmeticContract::weighted_joint_single_pass &&
            arithmetic!=ArithmeticContract::weighted_joint_role_compact &&
            arithmetic!=ArithmeticContract::weighted_joint_role_resume &&
            arithmetic!=ArithmeticContract::weighted_joint_role_continuous)
            throw Error(ErrorKind::invalid_limits,"unknown sparse arithmetic contract");
        const bool resume=arithmetic==ArithmeticContract::weighted_joint_role_resume;
        const bool continuous=arithmetic==ArithmeticContract::weighted_joint_role_continuous;
        const auto expected=(arithmetic==ArithmeticContract::weighted_joint_single_pass ||
            arithmetic==ArithmeticContract::weighted_joint_role_compact || resume || continuous)?1U:2U;
        if (limits.policy_reads_per_row!=expected || resume!=(limits.max_restored_rows!=0) ||
            (continuous ? (limits.max_epochs!=role_continuous_epochs && limits.max_epochs!=role_five_epochs && !budgeted(limits))
                        : limits.max_epochs!=epoch_limit) ||
            (limits.omit_zero_families && !continuous) ||
            ((resume || continuous) && (limits.max_stage_rows>role_resume_stage_rows || limits.max_stage_slots>role_resume_stage_slots)))
            throw Error(ErrorKind::invalid_limits,"sparse read count differs from arithmetic contract");
        return arithmetic;
    }
    static policy::Limits quantizer_limits(const Limits& limits) {
        const auto f = forecast(limits);
        if (f.work > limits.max_work) throw Error(ErrorKind::invalid_limits, "no work remains for quantizer owner");
        policy::Limits q;
        q.work = f.quantizer_work;
        q.integer_bits = 704;
        q.entries = limits.max_entries;
        q.integer_payload_bits = limits.max_payload_bits;
        q.profile = policy::Profile::legacy;
        q.division_kernel = policy::DivisionKernel::separate;
        q.mixed_cache = false;
        return q;
    }
    [[noreturn]] void reject(ErrorKind kind, const char* message) {
        poisoned_ = true;
        throw Error(kind, message);
    }
    void healthy() const {
        if (poisoned_) throw Error(ErrorKind::failed_owner, "sparse strategy store failed closed");
        if (catalog_->failed()) throw Error(ErrorKind::failed_owner, "sparse strategy catalog failed");
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
        if(cold_ && cold_->failed())throw Error(ErrorKind::failed_owner,"cold backing failed");
#endif
    }
    void charge(std::uint64_t amount) {
        if (amount > forecast_.own_work - receipt_.work)
            reject(ErrorKind::resource_limit, "sparse strategy component work exceeded");
        receipt_.work += amount;
    }
    void check_epoch(const EpochLease& lease);
    void release(std::uint64_t generation, bool complete) noexcept {
        if (active_ && generation_ == generation) {
            active_ = false;
            if (!complete) poisoned_ = true;
        }
    }
    static DefaultPolicyTable make_uniform_defaults() noexcept {
        DefaultPolicyTable table{};
        for (std::size_t count = 1; count <= action_limit; ++count) {
            const auto base = grid / count;
            const auto remainder = grid % count;
            for (std::size_t action = 0; action < count; ++action)
                table[count][action] = base + (action < remainder ? 1 : 0);
        }
        return table;
    }
    static std::size_t entry_payload_bits(const Entry& entry, std::size_t actions) {
        std::size_t bits = 2'048 + 64 * actions;
        for (const auto& x : entry.regrets) bits += magnitude_bits(x);
        for (const auto& x : entry.averages) bits += magnitude_bits(x);
        return bits;
    }
    [[nodiscard]] std::size_t current_count() const noexcept {
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
        if(cold_)return static_cast<std::size_t>(cold_->receipt().visible);
#endif
        return current_.size();
    }
    [[nodiscard]] std::size_t pending_count() const noexcept {
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
        if(cold_)return cold_pending_rows_;
#endif
        return pending_.size();
    }
    [[nodiscard]] std::size_t staged_count() const noexcept {
#ifdef OPENPOKER_ROLE_COLD_STAGE_LEASE_MARK
        // The sealed lease proves membership and per-row uniqueness until
        // release. Only its successful Stage census must survive to commit.
        if(cold_)return pending_ready_?epoch_stage_rows_:0;
#endif
        return staged_ids_.size();
    }
    void refresh_receipt() {
        receipt_.current_rows = current_count();
        receipt_.pending_rows = pending_count();
        receipt_.current_slots = current_slots_;
        receipt_.pending_slots = pending_slots_;
        receipt_.peak_payload_bits = std::max(receipt_.peak_payload_bits,
            current_payload_bits_ + pending_payload_bits_ + 2'048 * (staged_count()));
    }
    [[nodiscard]] bool compact_role() const noexcept {
        return arithmetic_==ArithmeticContract::weighted_joint_role_compact || role_resume() ||
            arithmetic_==ArithmeticContract::weighted_joint_role_continuous;
    }
    [[nodiscard]] bool role_resume() const noexcept {
        return arithmetic_==ArithmeticContract::weighted_joint_role_resume;
    }
    [[nodiscard]] bool four_epoch_role() const noexcept {
        return role_resume() || arithmetic_==ArithmeticContract::weighted_joint_role_continuous;
    }
    [[nodiscard]] std::size_t regret_width() const noexcept {return budgeted(limits_)?375:compact_role()?371+four_epoch_role():649;}
    [[nodiscard]] std::size_t average_width() const noexcept {return budgeted(limits_)?58:compact_role()?54+four_epoch_role():382;}
    [[nodiscard]] TypedCells typed_peak_limit() const noexcept {
        if(budgeted(limits_)) {
            const auto slots=persistent_slot_limit(limits_);
            return {slots,slots,slots};
        }
        return role_five_resident;
    }
    [[nodiscard]] TypedCells typed_committed_limit() const noexcept {
        if(budgeted(limits_)) {
            const auto slots=persistent_slot_limit(limits_);
            return {slots,slots,slots};
        }
        return role_five_committed;
    }
    static std::span<const Integer> family_values(const MenuArray<Integer>& family, std::size_t actions) {
        if (!family.empty()) return family.view();
        static const std::array<Integer, action_limit> zeroes{};
        return std::span(zeroes).first(actions);
    }
    std::span<const std::uint64_t> default_policy(std::size_t actions) const {
        return std::span(uniform_defaults_[actions]).first(actions);
    }
    std::span<const std::uint64_t> policy_values(const Entry& entry, std::size_t actions) const {
        if (!entry.units.empty() || !limits_.omit_uniform_policies) return entry.units.view();
        return default_policy(actions);
    }
    void validate_entry(const Entry& entry, std::size_t actions) const {
        const bool optional = limits_.omit_zero_families;
        if ((entry.regrets.size() != actions && !(optional && entry.regrets.empty())) ||
            (entry.averages.size() != actions && !(optional && entry.averages.empty())) ||
            !actions || actions > action_limit || policy_values(entry,actions).size() != actions)
            throw Error(ErrorKind::row_or_menu, "sparse strategy entry/menu width");
        const auto regrets = family_values(entry.regrets, actions);
        const auto averages = family_values(entry.averages, actions);
        const auto units = policy_values(entry, actions);
        Integer positive_sum = 0;
        std::uint64_t unit_sum = 0;
        for (std::size_t i = 0; i < actions; ++i) {
            if (magnitude_bits(regrets[i]) > regret_width() || averages[i] < 0 ||
                magnitude_bits(averages[i]) > average_width())
                throw Error(ErrorKind::arithmetic, "sparse strategy cumulative integer bound");
            if (regrets[i] > 0) positive_sum += regrets[i];
            if (units[i] > grid - unit_sum)
                throw Error(ErrorKind::arithmetic, "sparse strategy policy partition overflow");
            unit_sum += units[i];
        }
        if (magnitude_bits(positive_sum) > regret_width()+2 || unit_sum != grid)
            throw Error(ErrorKind::arithmetic, "sparse strategy positive sum or policy partition");
    }
    Entry default_entry(std::size_t actions) const {
        Entry result;
        if (!limits_.omit_zero_families) {
            result.regrets.resize(actions);
            result.averages.resize(actions);
        }
        if (!limits_.omit_uniform_policies) {
            const auto units=default_policy(actions);
            result.units.assign(units.begin(),units.end());
        }
        return result;
    }
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
    // The storage wire is the existing checkpoint's exact signed 48-byte
    // regret, unsigned 8-byte average and unsigned Q52 units per action.
    static Integer decode_regret(const cold::Record& r,std::size_t at) {
#ifdef OPENPOKER_ROLE_COLD_LIMB_KERNEL
        return virtual_role_cold_limb_codec::decode(r,at);
#else
        Integer x=0;
        for(std::size_t i=6;i>0;--i) {x<<=64;x+=cold::word(r,at+8*(i-1));}
        if(cold::word(r,at+40)>>63)x-=Integer(1)<<384;
        return x;
#endif
    }
    static void encode_regret(cold::Record& r,std::size_t at,const Integer& value) {
#ifdef OPENPOKER_ROLE_COLD_LIMB_KERNEL
        virtual_role_cold_limb_codec::encode(r,at,value);
#else
        if(magnitude_bits(value)>375)throw Error(ErrorKind::arithmetic,"cold regret codec signed width");
        Integer x=value;
        if(x<0)x+=Integer(1)<<384;
        static const Integer mask=(Integer(1)<<64)-1;
        for(std::size_t i=0;i<6;++i) {
            cold::put(r,at+8*i,(x&mask).convert_to<std::uint64_t>());x>>=64;
        }
        if(x!=0)throw Error(ErrorKind::arithmetic,"cold regret codec leftover bits");
#endif
    }
    Entry decode_cold(const cold::Record& r,std::size_t actions) const {
#ifdef OPENPOKER_ROLE_COLD_KERNEL_PROFILE
        const virtual_role_cold_profile::Measure timer(virtual_role_cold_profile::Phase::decode);
#endif
        std::array<Integer,action_limit> rr{},aa{};
        std::array<std::uint64_t,action_limit> pp{};
        bool any_r=false,any_a=false;
        for(std::size_t i=0;i<actions;++i) {
            const auto at=cold::descriptor_bytes+i*cold::action_bytes;
            rr[i]=decode_regret(r,at);aa[i]=cold::word(r,at+48);pp[i]=cold::word(r,at+56);
            any_r=any_r||rr[i]!=0;any_a=any_a||aa[i]!=0;
        }
        Entry e;
#ifdef OPENPOKER_ROLE_COLD_LIMB_KERNEL
        if(any_r)e.regrets.assign(std::make_move_iterator(rr.begin()),std::make_move_iterator(rr.begin()+actions));
        if(any_a)e.averages.assign(std::make_move_iterator(aa.begin()),std::make_move_iterator(aa.begin()+actions));
#else
        if(any_r)e.regrets.assign(rr.begin(),rr.begin()+actions);
        if(any_a)e.averages.assign(aa.begin(),aa.begin()+actions);
#endif
        if(!std::ranges::equal(std::span(pp).first(actions),default_policy(actions)))
            e.units.assign(pp.begin(),pp.begin()+actions);
        e.payload_bits=entry_payload_bits(e,actions);validate_entry(e,actions);return e;
    }
    cold::Record encode_cold(const cold::Shape& shape,const Entry& e) const {
#ifdef OPENPOKER_ROLE_COLD_KERNEL_PROFILE
        const virtual_role_cold_profile::Measure timer(virtual_role_cold_profile::Phase::encode);
#endif
        cold::Record r{};
        const auto actions=static_cast<std::size_t>(shape.actions);
        cold::put(r,0,shape.actor);cold::put(r,8,shape.holding);cold::put(r,16,shape.ordinal);
        cold::put(r,24,shape.source);cold::put(r,32,shape.actions);
#ifdef OPENPOKER_ROLE_COLD_SPARSE_ENCODE
        const auto rr=e.regrets.view();
#else
        const auto rr=family_values(e.regrets,actions);
#endif
        const auto aa=family_values(e.averages,actions);
        const auto pp=policy_values(e,actions);
        for(std::size_t i=0;i<actions;++i) {
            const auto at=cold::descriptor_bytes+i*cold::action_bytes;
#ifdef OPENPOKER_ROLE_COLD_SPARSE_ENCODE
            // The value-initialized record already represents an omitted zero family.
            if(!rr.empty())encode_regret(r,at,rr[i]);
#else
            encode_regret(r,at,rr[i]);
#endif
            if(aa[i]<0 || magnitude_bits(aa[i])>64)throw Error(ErrorKind::arithmetic,"cold average codec width");
            cold::put(r,at+48,aa[i].convert_to<std::uint64_t>());cold::put(r,at+56,pp[i]);
        }
        return r;
    }
#endif
    void stage_impl(EpochLease& lease, RowId id, std::span<const Integer> raw_regrets,
                    std::span<const Integer> raw_averages, const Integer& raw_average_denominator,
                    const Integer& raw_regret_denominator);
    void commit_impl();

public:
    class EpochLease final {
        friend class Store;
        Store* owner_ = nullptr;
        std::uint64_t generation_ = 0;
        std::map<RowId, Observed> observed_;
        std::size_t slots_ = 0;
        std::uint64_t reads_ = 0;
        std::size_t complete_rows_ = 0;
        bool observed_rows_consumed_ = false;
        bool raw_complete_ = false;
        bool live_ = false;
        EpochLease(Store& owner, std::uint64_t generation) : owner_(&owner), generation_(generation), live_(true) {}
        void check() const {
            if (!owner_) throw Error(ErrorKind::lease_generation, "moved-from sparse epoch lease");
            owner_->check_epoch(*this);
        }
        [[nodiscard]] bool staged_complete() const noexcept {
            return owner_ && raw_complete_ && owner_->pending_ready_ &&
                owner_->epoch_stage_rows_==observed_.size() &&
                owner_->epoch_stage_slots_==slots_;
        }
    public:
        EpochLease() = default;
        EpochLease(const EpochLease&) = delete;
        EpochLease& operator=(const EpochLease&) = delete;
        EpochLease(EpochLease&& other) noexcept
            : owner_(std::exchange(other.owner_, nullptr)), generation_(other.generation_),
              observed_(std::move(other.observed_)), slots_(other.slots_), reads_(other.reads_),
              complete_rows_(other.complete_rows_), observed_rows_consumed_(other.observed_rows_consumed_),
              raw_complete_(other.raw_complete_),
              live_(std::exchange(other.live_, false)) {}
        EpochLease& operator=(EpochLease&& other) noexcept {
            if (this != &other) {
                if (live_ && owner_) owner_->release(generation_, staged_complete());
                owner_ = std::exchange(other.owner_, nullptr); generation_ = other.generation_;
                observed_ = std::move(other.observed_); slots_ = other.slots_; reads_ = other.reads_;
                complete_rows_ = other.complete_rows_; observed_rows_consumed_ = other.observed_rows_consumed_;
                raw_complete_ = other.raw_complete_;
                live_ = std::exchange(other.live_, false);
            }
            return *this;
        }
        ~EpochLease() { if (live_ && owner_) owner_->release(generation_, staged_complete()); }

        [[nodiscard]] bool raw_policy_ready() const noexcept {
            return owner_ && live_ && owner_->active_ && owner_->generation_ == generation_ &&
                   !owner_->poisoned_ && !owner_->catalog_->failed() && !raw_complete_;
        }
        [[nodiscard]] ArithmeticContract arithmetic_contract() const {
            check();
            return owner_->arithmetic_contract();
        }
        [[nodiscard]] const std::array<std::size_t,2>& declared_hand_counts() const {
            check();
            return owner_->hand_counts_;
        }
        [[nodiscard]] FrozenPolicyView frozen_policy(Cursor cursor, std::size_t actor, std::size_t holding) {
            check();
            try {
                if (raw_complete_ || actor > 1 || holding >= owner_->hand_counts_[actor])
                    owner_->reject(ErrorKind::row_or_menu, "sparse frozen policy read outside active walk");
                if(budgeted(owner_->limits_) && (owner_->receipt_.reads>=owner_->limits_.max_reads ||
                    reads_>=owner_->limits_.max_stage_rows))
                    owner_->reject(ErrorKind::resource_limit,"sparse lifetime policy read quota");
                owner_->charge(160 + 32 * action_limit +
                    2 * row_map_work(owner_->limits_.max_rows_touched));
                if (++reads_ > owner_->limits_.max_reads || ++owner_->receipt_.reads > owner_->limits_.max_reads)
                    owner_->reject(ErrorKind::resource_limit, "sparse policy read limit exceeded");
                const auto info = owner_->history_->decision_key(cursor);
                if (info.actor != actor || !info.actions || info.actions > action_limit)
                    owner_->reject(ErrorKind::row_or_menu, "sparse policy history actor/menu mismatch");
                if(budgeted(owner_->limits_) &&
                    owner_->receipt_.staged_slots+slots_+info.actions>owner_->limits_.max_slots_touched)
                    owner_->reject(ErrorKind::resource_limit,"sparse lifetime observed slot quota");
                std::array<std::string_view, action_limit> tokens{};
                owner_->history_->decision_actions(cursor, std::span(tokens).first(info.actions));
                const auto actions=std::span(tokens).first(info.actions);
                RowId id;
                catalog::RowView catalog_row;
                if (owner_->limits_.resolve_view_leased) {
                    const auto resolved=owner_->catalog_->resolve_view(*owner_->history_,cursor,actor,holding,
                        owner_->hand_counts_[actor],info.source,actions);
                    id=resolved.id;catalog_row=resolved.view;
                } else {
                    id=owner_->catalog_->resolve(*owner_->history_,cursor,actor,holding,
                        owner_->hand_counts_[actor],info.source,actions);
                    catalog_row=owner_->catalog_->view(id);
                }
                if (catalog_row.actor != actor || catalog_row.holding_index != holding ||
                    catalog_row.source_menu_ref != info.source || catalog_row.actions.size() != info.actions)
                    owner_->reject(ErrorKind::row_or_menu, "sparse catalog row/menu mismatch");
                const auto current = owner_->current_.find(id);
                auto observation = observed_.lower_bound(id);
                const bool needs_observation = observation == observed_.end() || observation->first != id;
                const auto next_entries = owner_->current_count() + owner_->pending_count() +
                    owner_->staged_count() + observed_.size() +
                    static_cast<std::size_t>(needs_observation);
                const auto next_payload = owner_->current_payload_bits_ + owner_->pending_payload_bits_ +
                    2'048 * (owner_->staged_count() + observed_.size() + static_cast<std::size_t>(needs_observation));
                if (next_entries > owner_->forecast_.entries || next_entries > owner_->limits_.max_entries ||
                    next_payload > owner_->limits_.max_payload_bits ||
                    (needs_observation && (observed_.size() + 1 > owner_->limits_.max_stage_rows ||
                        slots_ + info.actions > owner_->limits_.max_stage_slots)))
                    owner_->reject(ErrorKind::resource_limit, "sparse lease directory exceeds its reservation");
                auto seen_position = observation;
                bool inserted = false;
                if (needs_observation) {
                    seen_position = observed_.emplace_hint(observation, id,
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
                        Observed{Seen{info.actions,0}, {}, {}, {}}
#else
                        Seen{info.actions,0}
#endif
                    );
                    inserted = true;
                }
                auto& seen = *seen_position;
                if (inserted) {
                    slots_ += info.actions;
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
                    if(owner_->cold_) {
                        owner_->charge_codec(cold_policy_work);
                        seen.second.shape={actor,holding,catalog_row.public_ordinal,info.source,info.actions};
                        seen.second.record=owner_->cold_->lookup(seen.second.shape);
                        {
#ifdef OPENPOKER_ROLE_COLD_KERNEL_PROFILE
                            const virtual_role_cold_profile::Measure timer(virtual_role_cold_profile::Phase::policy);
#endif
                            const auto defaults=owner_->default_policy(info.actions);
                            for(std::size_t i=0;i<info.actions;++i)
                                seen.second.units[i]=seen.second.record?
                                    cold::word(*seen.second.record,cold::descriptor_bytes+i*cold::action_bytes+56):defaults[i];
                        }
                        const auto n=observed_.size();
                        owner_->cold_metrics_.peak_cached_records=std::max<std::uint64_t>(owner_->cold_metrics_.peak_cached_records,n);
                        owner_->cold_metrics_.peak_cache_bytes=std::max<std::uint64_t>(owner_->cold_metrics_.peak_cache_bytes,n*cold_cache_node_bytes);
                        const auto hits=owner_->cold_->receipt().hits-owner_->cold_epoch_hits_;
                        owner_->cold_metrics_.peak_cached_present=std::max(owner_->cold_metrics_.peak_cached_present,hits);
                    }
#endif
                } else if (seen.second.actions != info.actions) {
                    owner_->reject(ErrorKind::row_or_menu, "sparse observed menu changed");
                }
                if (++seen.second.reads > owner_->limits_.policy_reads_per_row)
                    owner_->reject(ErrorKind::incomplete_walk, "sparse row read too many times");
                if (seen.second.reads == owner_->limits_.policy_reads_per_row) ++complete_rows_;
                std::span<const std::uint64_t> units;
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
                if(owner_->cold_)units=std::span(seen.second.units).first(info.actions);
                else
#endif
                if (current != owner_->current_.end()) units = owner_->policy_values(current->second,info.actions);
                else units = owner_->default_policy(info.actions);
                const auto descriptor_bits = owner_->current_payload_bits_ + owner_->pending_payload_bits_ +
                    2'048 * (observed_.size() + owner_->staged_count());
                owner_->receipt_.peak_payload_bits = std::max(owner_->receipt_.peak_payload_bits, descriptor_bits);
                if (descriptor_bits > owner_->limits_.max_payload_bits ||
                    owner_->current_count() + owner_->pending_count() + observed_.size() + owner_->staged_count() >
                        owner_->forecast_.entries)
                    owner_->reject(ErrorKind::resource_limit, "sparse lease directory reservation exceeded");
                if (units.size() != info.actions) owner_->reject(ErrorKind::row_or_menu, "sparse policy row width");
                return {id, {static_cast<std::uint64_t>(actor), static_cast<std::uint64_t>(holding),
                         catalog_row.public_ordinal, 0, catalog_row.actions}, units};
            } catch (...) { owner_->poisoned_ = true; throw; }
        }

        // Call only after the raw front door has accepted complete row/slot/visit coverage.
        void seal_raw_walk(std::size_t rows, std::size_t slots, std::uint64_t reads) {
            check();
            try {
                if (raw_complete_ || rows != observed_.size() || slots != slots_ || reads != reads_ ||
                    reads != owner_->limits_.policy_reads_per_row * rows || complete_rows_ != observed_.size())
                    owner_->reject(ErrorKind::incomplete_walk, "sparse raw walk is not a complete two-seat pass");
                owner_->charge(rows * 128); // bounded seal plus eventual observed-directory release
                raw_complete_ = true;
            } catch (...) { owner_->poisoned_ = true; throw; }
        }
        template<class Callback>
        void consume_observed_rows(Callback&& callback) {
            check();
            if (!raw_complete_) owner_->reject(ErrorKind::incomplete_walk, "sparse rows are unavailable before walk seal");
            if (observed_rows_consumed_) owner_->reject(ErrorKind::incomplete_walk, "sparse row enumeration is one-shot");
            owner_->charge(budgeted(owner_->limits_)?
                observed_.size()*(256+row_map_work(owner_->limits_.max_stage_rows)):
                owner_->forecast_.enumeration_work / owner_->limits_.max_epochs);
            observed_rows_consumed_ = true;
            try {
                for (const auto& [id, seen] : observed_) callback(id, seen.actions, seen.reads);
            } catch (...) { owner_->poisoned_ = true; throw; }
        }
        void stage(RowId id, std::span<const Integer> raw_regrets,
                   std::span<const Integer> raw_averages, const Integer& raw_average_denominator,
                   const Integer& raw_regret_denominator) {
#ifdef OPENPOKER_ROLE_STAGE_DIAGNOSTICS
            virtual_role_stage_diagnostics::mark(virtual_role_stage_diagnostics::Boundary::store);
#endif
            if (!owner_) throw Error(ErrorKind::lease_generation, "moved-from sparse epoch lease");
            owner_->stage_impl(*this, id, raw_regrets, raw_averages,
                               raw_average_denominator, raw_regret_denominator);
        }
        void stage(RowId id, std::span<const Integer> raw_regrets,
                   std::span<const Integer> raw_averages, const Integer& raw_average_denominator) {
            if (!owner_) throw Error(ErrorKind::lease_generation, "moved-from sparse epoch lease");
            owner_->stage_impl(*this, id, raw_regrets, raw_averages,
                               raw_average_denominator, owner_->regret_denominator_value());
        }
    };

private:
    static Limits admit_catalog_storage(const Catalog& owner,Limits limits) {
        if ((limits.catalog_seen_storage!=catalog::Limits::SeenStorage::eager_bitmap &&
             limits.catalog_seen_storage!=catalog::Limits::SeenStorage::first_holding_inline) ||
            owner.admitted_limits().seen_storage!=limits.catalog_seen_storage ||
            owner.admitted_limits().combined_views!=limits.resolve_view_leased ||
            owner.admitted_limits().max_menu_actions!=limits.catalog_max_menu_actions)
            throw Error(ErrorKind::invalid_limits,"sparse strategy Catalog storage contract mismatch");
        return limits;
    }
public:
    Store(Catalog& catalog_owner, History& history_owner, std::array<std::size_t, 2> declared_hand_counts,
          Limits limits = {},ArithmeticContract arithmetic=ArithmeticContract::uniform_public_proof9
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
          ,std::unique_ptr<ColdBacking> backing={}
#endif
          )
        :
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
          cold_(std::move(backing)),
#endif
          limits_(admit_catalog_storage(catalog_owner,limits)), forecast_(forecast(limits)), arithmetic_(admit_arithmetic(arithmetic,limits)),
          history_(&history_owner), catalog_(&catalog_owner),
          hand_counts_(declared_hand_counts), quantizer_(quantizer_limits(limits)),
          uniform_defaults_(make_uniform_defaults()) {
        const auto& catalog_limits = catalog_owner.admitted_limits();
        const auto& catalog_receipt = catalog_owner.receipt();
        const auto required_catalog_lookups = limits.resolve_view_leased?limits.max_reads:
            limits.max_reads*2+limits.max_epochs*limits.max_stage_rows+2*limits.max_restored_rows;
        const bool weighted=arithmetic_==ArithmeticContract::weighted_joint_fixed_tree ||
            arithmetic_==ArithmeticContract::weighted_joint_single_pass ||
            compact_role();
        const bool dimensions_ok=weighted ?
            (declared_hand_counts[0] && declared_hand_counts[1] &&
             declared_hand_counts[0]<=limits.catalog_max_holding_count &&
             declared_hand_counts[1]<=limits.catalog_max_holding_count) :
            (declared_hand_counts==std::array<std::size_t,2>{2,2} && limits.catalog_max_holding_count==2);
        if (!dimensions_ok || catalog_owner.failed() ||
            !catalog_owner.owns_identity(history_owner, declared_hand_counts) ||
            catalog_limits.max_holding_count > limits.catalog_max_holding_count ||
            catalog_limits.max_public_blocks > limits.catalog_max_public_blocks ||
            catalog_receipt.lookups > catalog_limits.max_lookups ||
            required_catalog_lookups > catalog_limits.max_lookups - catalog_receipt.lookups ||
            catalog_receipt.work > catalog_limits.max_work ||
            forecast_.catalog_read_work > catalog_limits.max_work - catalog_receipt.work)
            throw Error(ErrorKind::invalid_limits, "sparse strategy epoch declared catalog contract mismatch");
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
#ifdef OPENPOKER_ROLE_PAGED_COLD_TRAINING
        const auto& d=limits_.durable;
        if(!cold_ || !limits_.cold_backing || !durable_batch(limits_) ||
            arithmetic_!=ArithmeticContract::weighted_joint_role_continuous ||
            declared_hand_counts!=std::array{limits_.catalog_max_holding_count,limits_.catalog_max_holding_count} ||
            d.absolute_start!=32 || d.terminal_export || limits_.max_epochs!=16 ||
            limits_.max_rows_touched>virtual_role_authenticated_pages::query_cap ||
            cold_->failed() || cold_->receipt().commits ||
            sizeof(ColdBacking)>forecast_.backing_bytes)
            throw Error(ErrorKind::invalid_limits,"paged cold backing named T32+16 admission");
        const auto& generation=cold_->generation();
        const auto& census=generation.root.base.aggregate;
        const TypedCells cells{census[4],census[5],census[6]};
        if(generation.epoch!=d.absolute_start || generation.rows!=d.prior_extent ||
            census[0]!=d.prior_indexed || census[1]!=d.prior_live || census[2]!=d.prior_slots ||
            census[3]>forecast_.payload_bits || !cells.fits(typed_committed_limit()))
            throw Error(ErrorKind::invalid_limits,"paged cold backing exact authenticated predecessor census");
        current_slots_=census[2];current_payload_bits_=census[3];
        receipt_.committed_cells=cells;receipt_.requested_peak_cells.include_peak(cells);
        refresh_receipt();
#else
        if(limits_.cold_backing!=bool(cold_) || (cold_ &&
            (arithmetic_!=ArithmeticContract::weighted_joint_role_continuous ||
             declared_hand_counts!=std::array{limits_.catalog_max_holding_count,limits_.catalog_max_holding_count} ||
             cold_->admitted_limits()!=cold_limits(limits_) ||
             cold_->failed() || cold_->receipt().commits ||
             (!durable_batch(limits_) && (cold_->receipt().work!=512 || cold_->receipt().directory)))))
            throw Error(ErrorKind::invalid_limits,"cold backing owner admission mismatch");
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
        if(cold_ && cold_->batch_mode()!=durable_batch(limits_))
            throw Error(ErrorKind::invalid_limits,"cold backing batch owner mode mismatch");
        if(durable_batch(limits_)) {
            const auto& d=limits_.durable;
            const auto& b=cold_->receipt();
            const auto& a=cold_->append_receipt();
            const auto& q=cold_->batch_receipt();
            const auto& census=cold_->restored_census();
            const auto initial_work=512+(d.absolute_start?16*d.prior_extent+
                d.prior_indexed*(512+cold::map_work(d.persistent_rows)+128)+1024+
                d.prior_live*(cold::record_work+cold::reopen_census_row_work):0)
#ifdef OPENPOKER_ROLE_COLD_SEQUENTIAL_REOPEN
                +(d.absolute_start?cold::sequential_sort_work(d.prior_live):0)
#endif
                ;
            const TypedCells cells{census.regret_cells,census.average_cells,census.policy_cells};
            if(cold_->admitted_batch_plan()!=cold_plan(limits_) || cold_->reservation()!=forecast_.backing ||
                b.work!=initial_work || b.directory!=d.prior_indexed || b.visible!=d.prior_live ||
                b.file_extent!=d.prior_extent || a.committed_extent!=d.prior_extent ||
                b.reads || b.lookups || b.staged || b.writes || b.exports || b.export_rows ||
                q.reopen_hash_bytes!=d.prior_extent || q.reopen_hash_entries!=d.prior_indexed ||
                q.restored_entries!=d.prior_indexed || q.validated_live_records!=d.prior_live ||
                q.restored_census_work!=d.prior_live*cold::reopen_census_row_work ||
#ifdef OPENPOKER_ROLE_COLD_SEQUENTIAL_REOPEN
                q.sequential_bytes!=d.prior_extent || q.sequential_live_bytes!=a.live_bytes ||
                q.sequential_seeks!=1 || q.sequential_sorted_entries!=d.prior_live ||
                q.sequential_order_work!=cold::sequential_sort_work(d.prior_live) ||
#endif
                q.restored_shape_visits || cold_->restored_shapes_visited() ||
                census.rows!=d.prior_live || census.slots!=d.prior_slots ||
                census.payload_bits>forecast_.payload_bits || !cells.fits(typed_committed_limit()))
                throw Error(ErrorKind::invalid_limits,"cold durable admitted predecessor census mismatch");
            current_slots_=census.slots;current_payload_bits_=census.payload_bits;
            receipt_.committed_cells=cells;receipt_.requested_peak_cells.include_peak(cells);
            refresh_receipt();
        }
#endif
#endif
#endif
        charge(forecast_.constructor_work);
    }
    Store(const Store&) = delete;
    Store& operator=(const Store&) = delete;
    [[nodiscard]] const Receipt& receipt() const noexcept { return receipt_; }
    [[nodiscard]] const Forecast& admitted_forecast() const noexcept { return forecast_; }
    [[nodiscard]] ArithmeticContract arithmetic_contract() const noexcept { return arithmetic_; }
    [[nodiscard]] const Integer& regret_denominator_value() const {
        if (arithmetic_==ArithmeticContract::uniform_public_proof9) return regret_denominator;
        if (compact_role()) {static const Integer role=Integer(1)<<365;return role;}
        // Immutable scalar constants fit the existing fixed scratch/metadata
        // envelope. Legacy construction never initializes these joint values.
        static const Integer joint=Integer(1)<<625;
        return joint;
    }
    [[nodiscard]] const Integer& average_denominator_value() const {
        if (arithmetic_==ArithmeticContract::uniform_public_proof9) return average_denominator;
        if (compact_role()) {static const Integer role=Integer(1)<<52;return role;}
        static const Integer joint=Integer(1)<<364;
        return joint;
    }
    [[nodiscard]] std::size_t committed_epochs() const noexcept { return committed_epochs_; }
    [[nodiscard]] bool failed() const noexcept { return poisoned_ || catalog_->failed() || quantizer_.failed()
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
            || (cold_ && cold_->failed())
#endif
            ; }
    [[nodiscard]] bool raw_policy_ready() const noexcept { return active_ && !failed(); }
    // The caller establishes checkpoint provenance before submitting bytes.
    // Defined with the native decoder so all entries pass the same validation.
    inline void restore_role_checkpoint(std::span<const unsigned char> image);
    // Optional read-only export, at most once per committed epoch. Spans are callback-scoped; the
    // callback cost is owned by its caller and must be metered there.
    template<bool ObserveFamilies=false, class Callback>
    void visit_committed(Callback&& callback) {
        healthy();
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
        if(cold_)reject(ErrorKind::invalid_limits,"cold backing requires canonical streaming export");
#endif
        if (active_ || visitor_active_ || pending_ready_ || !committed_epochs_ ||
            last_exported_epoch_ >= committed_epochs_)
            reject(ErrorKind::active_lease, "sparse committed image export is out of phase");
        const auto rows = current_.size();
        const auto slots = current_slots_;
        if (limits_.final_only_export && committed_epochs_!=limits_.max_epochs)
            reject(ErrorKind::active_lease,"sparse committed export outside final schedule");
        const auto calls=limits_.final_only_export?std::size_t{1}:limits_.max_epochs;
        const auto factor=limits_.final_only_export?limits_.max_epochs:cumulative_exports(limits_.max_epochs);
        if (receipt_.export_rows + rows > factor * limits_.max_stage_rows + calls * receipt_.restored_rows ||
            receipt_.export_slots + slots > factor * limits_.max_stage_slots + calls * receipt_.restored_slots)
            reject(ErrorKind::resource_limit, "sparse committed export census exceeded");
        const auto work = 128 + rows * 256 + slots * (copy_cost(649) + copy_cost(382) + 8);
        charge(work);
        ++receipt_.export_calls;
        last_exported_epoch_ = committed_epochs_;
        receipt_.export_rows += rows;
        receipt_.export_slots += slots;
        visitor_active_ = true;
        try {
            for (const auto& [id, entry] : current_) {
                const auto actions = entry.actions();
                const auto rr = family_values(entry.regrets, actions);
                const auto aa = family_values(entry.averages, actions);
                const auto units = policy_values(entry, actions);
                if constexpr (ObserveFamilies)
                    callback(id, rr, aa, units, FamilyStorage{entry.regrets.size(), entry.averages.size(),
                        entry.regrets.capacity(), entry.averages.capacity(), entry.units.size(), entry.units.capacity()});
                else
                    callback(id, rr, aa, units);
            }
            visitor_active_ = false;
        } catch (...) { visitor_active_ = false; poisoned_ = true; throw; }
    }
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
    [[nodiscard]] const cold::Receipt& cold_receipt() const {
        if(!cold_)throw Error(ErrorKind::invalid_limits,"no cold backing owner");
        return cold_->receipt();
    }
    [[nodiscard]] const ColdMetrics& cold_metrics() const noexcept{return cold_metrics_;}
#ifdef OPENPOKER_ROLE_PAGED_COLD_TRAINING
    void bind_paged_history(std::uint64_t budget) {cold_->bind_history(*history_,budget);}
    [[nodiscard]] const ColdBacking& paged_backing() const noexcept {return *cold_;}
#else
#ifdef OPENPOKER_ROLE_COLD_APPEND_LOG
    [[nodiscard]] const cold::AppendReceipt& append_receipt() const {
        if(!cold_)throw Error(ErrorKind::invalid_limits,"no cold append owner");
        return cold_->append_receipt();
    }
#endif
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
    [[nodiscard]] const cold::BatchReceipt& cold_batch_receipt() const {
        if(!cold_ || !durable_batch(limits_))throw Error(ErrorKind::invalid_limits,"no durable cold owner");
        return cold_->batch_receipt();
    }
    template<class Callback> void visit_cold_restored_shapes(Callback&& callback) {
        healthy();
        if(!cold_ || !durable_batch(limits_) || active_ || visitor_active_ || pending_ready_ ||
            generation_ || committed_epochs_)
            reject(ErrorKind::active_lease,"durable cold descriptor visit requires fresh local owner");
        visitor_active_=true;
        try {cold_->visit_restored_shapes(std::forward<Callback>(callback));visitor_active_=false;}
        catch(...){visitor_active_=false;poisoned_=true;throw;}
    }
    [[nodiscard]] std::pair<cold::BatchSnapshot,cold::BatchDigest> close_cold_batch() {
        healthy();
        if(!cold_ || !durable_batch(limits_) || active_ || visitor_active_ || pending_ready_ ||
            committed_epochs_!=limits_.max_epochs ||
            receipt_.export_calls!=static_cast<std::size_t>(limits_.durable.terminal_export))
            reject(ErrorKind::active_lease,"durable cold close requires complete local batch and export schedule");
        try {return cold_->close_batch();}catch(...){poisoned_=true;throw;}
    }
#endif
    template<class Callback> void visit_committed_cold(Callback&& callback) {
        healthy();
        if(!cold_ || active_ || visitor_active_ || pending_ready_ ||
           committed_epochs_!=limits_.max_epochs || last_exported_epoch_>=committed_epochs_
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
           || (durable_batch(limits_) && !limits_.durable.terminal_export)
#endif
           )
            reject(ErrorKind::active_lease,"cold committed export outside final schedule");
        const auto rows=current_count(),slots=current_slots_;
        if(rows>persistent_row_limit(limits_) || slots>persistent_slot_limit(limits_) || !current_.empty() || !pending_.empty())
            reject(ErrorKind::resource_limit,"cold export census or numerical residency");
        charge(128+rows*256+slots*(copy_cost(649)+copy_cost(382)+8));
        visitor_active_=true;
        try {
            std::size_t actual_rows=0,actual_slots=0;
            cold_->visit_committed([&](const cold::Record& r) {
                ++actual_rows;actual_slots+=cold::shape_of(r).actions;callback(r);
            });
            if(actual_rows!=rows || actual_slots!=slots)
                reject(ErrorKind::arithmetic,"cold export logical census mismatch");
            ++receipt_.export_calls;last_exported_epoch_=committed_epochs_;
            receipt_.export_rows+=rows;receipt_.export_slots+=slots;visitor_active_=false;
        }catch(...){visitor_active_=false;poisoned_=true;throw;}
    }
    void finish_cold() {
        healthy();if(!cold_ || durable_batch(limits_) || last_exported_epoch_!=limits_.max_epochs)
            reject(ErrorKind::active_lease,"cold backing close before final export");
        try{cold_->finish();}catch(...){poisoned_=true;throw;}
    }
#endif
#endif
    [[nodiscard]] EpochLease begin_epoch(ProposalLaw law) {
        healthy();
        const auto expected=arithmetic_==ArithmeticContract::uniform_public_proof9?
            ProposalLaw::uniform_public:ProposalLaw::true_joint;
        if (law != expected)
            reject(ErrorKind::invalid_limits, "sparse proposal law differs from constructor-bound arithmetic");
        if (active_ || visitor_active_) reject(ErrorKind::active_lease, "one sparse epoch owner operation is already active");
        if (committed_epochs_ >= limits_.max_epochs || pending_ready_ || (role_resume() && !receipt_.restored_rows))
            reject(ErrorKind::epoch_limit, "sparse strategy epoch transition unavailable");
        charge(128);
        if (++generation_ == 0) reject(ErrorKind::lease_generation, "sparse epoch generation exhausted");
        active_ = true;
        epoch_stage_rows_ = epoch_stage_slots_ = epoch_quantized_rows_ = 0;
        epoch_growth_ = {};
        staged_ids_.clear(); pending_.clear();
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
        if(cold_) {
            try {
                cold_projection_={current_count(),current_slots_,current_payload_bits_,receipt_.committed_cells};
                cold_pending_rows_=0;cold_epoch_hits_=cold_->receipt().hits;
#ifdef OPENPOKER_ROLE_COLD_DURABLE_TRAINING
                if(durable_batch(limits_)) {
#ifndef OPENPOKER_ROLE_PAGED_COLD_TRAINING
                    if(limits_.durable.prior_indexed && !cold_->restored_shapes_visited())
                        reject(ErrorKind::invalid_limits,"durable predecessor descriptors not validated");
#endif
                    cold_->begin(limits_.durable.absolute_start+committed_epochs_+1);
                }else
#endif
                cold_->begin(committed_epochs_+1);
            }catch(...){poisoned_=true;throw;}
        }
#endif
        return EpochLease(*this, generation_);
    }
    void commit() { healthy(); if (active_ || visitor_active_) reject(ErrorKind::active_lease, "cannot commit while sparse epoch owner is active"); commit_impl(); }
private:
    friend class EpochLease;
};

inline void Store::check_epoch(const EpochLease& lease) {
    healthy();
    if (!lease.live_ || lease.owner_ != this || !active_ || lease.generation_ != generation_)
        reject(ErrorKind::lease_generation, "stale or foreign sparse epoch lease");
}

inline void Store::stage_impl(EpochLease& lease, RowId id, std::span<const Integer> raw_regrets,
                              std::span<const Integer> raw_averages, const Integer& raw_average_denominator,
                              const Integer& raw_regret_denominator) {
    check_epoch(lease);
    try {
        if (!lease.raw_complete_ || committed_epochs_ >= limits_.max_epochs || raw_regrets.empty() ||
            raw_regrets.size() != raw_averages.size() || raw_regrets.size() > action_limit)
            reject(ErrorKind::incomplete_walk, "sparse stage requires a complete walk and bounded row");
        const auto actions=raw_regrets.size();
        const bool omit = limits_.omit_zero_families;
        const bool omit_uniform = limits_.omit_uniform_policies;
        const bool typed = limits_.max_epochs==role_five_epochs || budgeted(limits_);
        const bool direct = limits_.direct_role_stage;
        if (epoch_stage_rows_+1>limits_.max_stage_rows || epoch_stage_slots_+actions>limits_.max_stage_slots ||
            receipt_.staged_rows+1>limits_.max_rows_touched || receipt_.staged_slots+actions>limits_.max_slots_touched)
            reject(ErrorKind::resource_limit,"sparse stage row/slot limit exceeded before work");
        charge((epoch_stage_rows_ == 0 ? 1'024 : 0) + 512 +
            2 * row_map_work(limits_.max_stage_rows) +
            2 * row_map_work(limits_.max_rows_touched) + stage_slot_work() * actions +
            (omit ? omit_zero_families_work(actions) : 0) +
            (omit_uniform ? omit_uniform_policies_work(actions) : 0) + (typed ? typed_stage_work : 0));
#ifdef OPENPOKER_ROLE_COLD_FRESH_AVERAGE_FAST
        if(durable_batch(limits_))charge(128);
#endif
        const auto seen = lease.observed_.find(id);
        if (seen == lease.observed_.end() || seen->second.reads != limits_.policy_reads_per_row ||
            seen->second.actions != raw_regrets.size())
            reject(ErrorKind::row_or_menu, "sparse stage row was not read in both target passes");
#ifdef OPENPOKER_ROLE_COLD_STAGE_LEASE_MARK
        const bool mark_existing=bool(cold_);
        auto staged_position=staged_ids_.end();
        bool duplicate=seen->second.staged;
        if(!mark_existing) {
            staged_position=staged_ids_.lower_bound(id);
            duplicate=staged_position!=staged_ids_.end() && staged_position->first==id;
        }
        if(duplicate)reject(ErrorKind::duplicate_stage,"duplicate sparse row stage");
#else
        auto staged_position = staged_ids_.lower_bound(id);
        if (staged_position != staged_ids_.end() && staged_position->first == id)
            reject(ErrorKind::duplicate_stage, "duplicate sparse row stage");
#endif
        if (!limits_.resolve_view_leased) {
            const auto row = catalog_->view(id);
            if (row.actor > 1 || row.holding_index >= hand_counts_[row.actor] ||
                row.actions.size() != raw_regrets.size())
                reject(ErrorKind::row_or_menu, "sparse stage catalog identity/menu mismatch");
        }
        // In leased mode the current generation's observed-directory find above
        // already proves that this exact owner-qualified RowId and action width
        // were validated by resolve_view. Catalog blocks and menus are immutable.
        // A foreign/unobserved id or duplicate stage still fails before this point.
        if (magnitude_bits(raw_regret_denominator) > 638 || raw_regret_denominator <= 0 ||
            raw_regret_denominator != regret_denominator_value() ||
            magnitude_bits(raw_average_denominator) > 381 || raw_average_denominator <= 0 ||
            (arithmetic_!=ArithmeticContract::uniform_public_proof9?
                raw_average_denominator!=average_denominator_value():
                Integer(average_denominator) % raw_average_denominator != 0))
            reject(ErrorKind::arithmetic, "sparse raw denominator outside exact fixed contract");
        // Direct role mode has already required the identical Q52
        // denominator above, so the exact conversion factor is one.
        const Integer average_factor = direct?Integer(1):Integer(average_denominator_value() / raw_average_denominator);
        if (magnitude_bits(average_factor) > (compact_role()?1U:317U))
            reject(ErrorKind::arithmetic, "sparse average scale bound");
        const auto predicted_entries = current_count() + pending_count() + staged_count() +
            lease.observed_.size() + 2;
        const auto predicted_payload = current_payload_bits_ + pending_payload_bits_ +
            2'048 + actions * (649 + 382 + 64) +
            2'048 * (lease.observed_.size() + staged_count() + 1) + 40'000;
        if (predicted_entries > forecast_.entries || predicted_entries > limits_.max_entries ||
            predicted_payload > limits_.max_payload_bits)
            reject(ErrorKind::resource_limit, "sparse stage temporary allocation exceeds its reservation");
        const auto old_it = current_.find(id);
        const Entry* old=old_it==current_.end()?nullptr:&old_it->second;
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
        if(cold_ && (!current_.empty() || !pending_.empty()))
            reject(ErrorKind::arithmetic,"cold backing must not retain numerical map images");
        std::optional<Entry> decoded;
        if(cold_ && seen->second.record) {
            charge_codec(cold_codec_work);
            decoded.emplace(decode_cold(*seen->second.record,actions));old=&*decoded;
        }
#endif
        const auto frozen = old ? policy_values(*old,actions) : default_policy(actions);
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
        if(cold_ && !std::ranges::equal(frozen,std::span(seen->second.units).first(actions)))
            reject(ErrorKind::arithmetic,"cold decoded policy differs from frozen lease");
#endif
        if (frozen.size()!=actions) reject(ErrorKind::row_or_menu,"sparse staged policy width");
#ifdef OPENPOKER_ROLE_STAGE_DIAGNOSTICS
        virtual_role_stage_diagnostics::mark(virtual_role_stage_diagnostics::Boundary::frozen);
#endif
        Integer regret_dot=0,raw_mass=0;
        for(std::size_t i=0;i<actions;++i) {
            if(magnitude_bits(raw_regrets[i])>(compact_role()?370U:648U) || raw_averages[i]<0 ||
                magnitude_bits(raw_averages[i])>(compact_role()?53U:383U))
                reject(ErrorKind::arithmetic,"sparse raw integer exceeds source bound");
            if (direct) {
                static const Integer upper=Integer(16)<<365;
                static const Integer lower=-upper;
                if (raw_regrets[i]<lower || raw_regrets[i]>upper)
                    reject(ErrorKind::arithmetic,"direct role raw regret exceeds payoff bound");
            }
            if (!direct || (raw_regrets[i]!=0 && frozen[i])) regret_dot+=raw_regrets[i]*frozen[i];
            raw_mass+=raw_averages[i];
            if(magnitude_bits(regret_dot)>(direct?424U:compact_role()?426U:703U) || magnitude_bits(raw_mass)>(compact_role()?55U:383U))
                reject(ErrorKind::arithmetic,"sparse raw row accumulation bound");
        }
        if(regret_dot!=0)reject(ErrorKind::arithmetic,"raw regret does not center on the leased policy");
        if (direct) {
            // The compact sampled-role contract permits either no opposing
            // visit, or the exact leased Q52 partition. Reject other
            // proportional masses, even if they would satisfy generic CFR.
            if (raw_mass!=0 && raw_mass!=grid)
                reject(ErrorKind::arithmetic,"direct role average mass outside zero or Q52");
            for(std::size_t i=0;i<actions;++i)
                if(raw_averages[i]!=(raw_mass==0?std::uint64_t{0}:frozen[i]))
                    reject(ErrorKind::arithmetic,"raw averages do not follow the leased policy");
        } else {
            for(std::size_t i=0;i<actions;++i)
                if(raw_averages[i]*grid!=raw_mass*frozen[i])
                    reject(ErrorKind::arithmetic,"raw averages do not follow the leased policy");
        }
        const bool regret_changed = std::any_of(raw_regrets.begin(), raw_regrets.end(),
                                                [](const Integer& x) { return x != 0; });
#ifdef OPENPOKER_ROLE_STAGE_DIAGNOSTICS
        virtual_role_stage_diagnostics::classify(old!=nullptr,regret_changed,raw_mass!=0);
#endif
        const bool update_regrets = !omit || regret_changed;
        const bool update_averages = !omit || raw_mass != 0;
        // Reject before copying/allocating a candidate row or entering the
        // Quantizer. The role walk proves the bound; the owner enforces it.
        if (limits_.scheduled_quantized_rows_per_epoch && regret_changed &&
            (epoch_quantized_rows_>=limits_.scheduled_quantized_rows_per_epoch ||
             receipt_.quantized_rows>=forecast_.max_quantized_rows))
            reject(ErrorKind::resource_limit,"sparse scheduled quantized row bound exceeded");
        if (typed) {
            const auto prior = old ? old->cells() : TypedCells{};
            const TypedCells row_cells{prior.regrets || update_regrets ? actions : 0,
                prior.averages || update_averages ? actions : 0, prior.policies || regret_changed ? actions : 0};
            const auto growth = epoch_growth_ + (row_cells-prior);
            const auto live = receipt_.committed_cells + pending_cells_ + row_cells;
            if (!growth.fits(role_world_growth) || !live.fits(typed_peak_limit()))
                reject(ErrorKind::resource_limit,"sparse typed row allocation exceeds preadmission");
            epoch_growth_ = growth;
            receipt_.requested_peak_cells.include_peak(live);
        }
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
        const auto old_payload=old?old->payload_bits:0;
        const auto old_cells=old?old->cells():TypedCells{};
#endif
#ifdef OPENPOKER_ROLE_COLD_FRESH_AVERAGE_FAST
        const bool fresh_average=durable_batch(limits_) && cold_ && direct && omit && omit_uniform &&
            typed && !old && !regret_changed && raw_mass==grid;
        if(fresh_average) {
            // The direct raw checks above establish zero signed regret,
            // absent prior value, and the exact default Q52 average vector.
            // Typed growth/peak accounting was already performed. Construct
            // the identical logical retained row without an Entry or six
            // signed-zero encoding loops. The cold owner still validates and
            // compacts the complete record before publication.
            if(!std::ranges::equal(frozen,default_policy(actions)))
                reject(ErrorKind::arithmetic,"fresh average Stage requires exact implicit policy");
            const auto& shape=seen->second.shape;
            cold::Record raw{};
            cold::put(raw,0,shape.actor);cold::put(raw,8,shape.holding);cold::put(raw,16,shape.ordinal);
            cold::put(raw,24,shape.source);cold::put(raw,32,shape.actions);
            std::size_t payload=2048+64*actions;
            std::uint64_t mass=0;
            for(std::size_t i=0;i<actions;++i) {
                const auto unit=frozen[i];
                if(unit>grid-mass || static_cast<std::size_t>(std::bit_width(unit))>average_width())
                    reject(ErrorKind::arithmetic,"fresh average Stage exact partition/width");
                mass+=unit;
                const auto at=cold::descriptor_bytes+i*cold::action_bytes;
                cold::put(raw,at+48,unit);cold::put(raw,at+56,unit);
                payload+=static_cast<std::size_t>(std::bit_width(unit));
            }
            if(mass!=grid)reject(ErrorKind::arithmetic,"fresh average Stage exact average mass");
            const TypedCells counts{0,actions,0};
            charge_codec(cold_codec_work);
            cold_->stage(shape,raw);
            ++cold_projection_.rows;cold_projection_.slots+=actions;
            cold_projection_.payload+=payload;cold_projection_.cells=cold_projection_.cells+counts;
            ++cold_pending_rows_;
            pending_payload_bits_+=payload;pending_slots_+=actions;pending_cells_=pending_cells_+counts;
            ++receipt_.fresh_average_rows;receipt_.fresh_average_slots+=actions;receipt_.fresh_average_payload+=payload;
        } else {
#endif
        Entry next=[&]() -> Entry {
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
            if(decoded)return std::move(*decoded);
#endif
            return old?*old:default_entry(actions);
        }();
        if (update_regrets && next.regrets.empty()) next.regrets.resize(actions);
        if (update_averages && next.averages.empty()) next.averages.resize(actions);
        for (std::size_t i = 0; i < raw_regrets.size(); ++i) {
            // A direct row's const input was checked above, before
            // allocation. Its average increment has the identical scale.
            if (!direct && (magnitude_bits(raw_regrets[i]) > (compact_role()?370U:648U) || raw_averages[i] < 0 ||
                magnitude_bits(raw_averages[i]) > (compact_role()?53U:383U)))
                reject(ErrorKind::arithmetic, "sparse raw integer exceeds source bound");
            if (update_regrets) next.regrets[i] += raw_regrets[i];
            if (update_averages) {
                if (direct) next.averages[i] += raw_averages[i];
                else {
                    const Integer average_delta = raw_averages[i] * average_factor;
                    if (magnitude_bits(average_delta) > average_width())
                        reject(ErrorKind::arithmetic, "sparse converted average bound");
                    next.averages[i] += average_delta;
                }
            }
        }
        next.payload_bits = entry_payload_bits(next,actions);
        const auto regrets = family_values(next.regrets, actions);
        const auto averages = family_values(next.averages, actions);
        Integer positive_sum = 0;
        for (std::size_t i = 0; i < actions; ++i) {
            if (magnitude_bits(regrets[i]) > regret_width() || averages[i] < 0 ||
                magnitude_bits(averages[i]) > average_width())
                reject(ErrorKind::arithmetic, "sparse cumulative integer bound before quantization");
            if (regrets[i] > 0) positive_sum += regrets[i];
        }
        if (magnitude_bits(positive_sum) > regret_width()+2)
            reject(ErrorKind::arithmetic, "sparse positive regret sum bound");
        if (regret_changed) {
            const auto before = quantizer_.receipt();
            receipt_.peak_payload_bits = std::max(receipt_.peak_payload_bits,
                current_payload_bits_ + pending_payload_bits_ +
                2'048 + actions * (649 + 382 + 64) +
                2'048 * (lease.observed_.size() + staged_count() + 1) + 40'000);
            const auto policy_image = quantizer_.regret_policy(next.regrets.view());
            const auto policy = policy_image.units();
            if (omit_uniform && std::ranges::equal(policy,default_policy(actions))) {
                next.units.clear();
            } else {
                next.units.assign(policy.begin(),policy.end());
            }
            receipt_.quantizer_work = quantizer_.receipt().work;
            receipt_.quantized_rows = quantizer_.receipt().rows;
            if (limits_.scheduled_quantized_rows_per_epoch) ++epoch_quantized_rows_;
            if (receipt_.quantizer_work > forecast_.quantizer_work ||
                receipt_.quantized_rows > forecast_.max_quantized_rows ||
                quantizer_.receipt().work - before.work > limits_.max_work - forecast_.work + forecast_.quantizer_work)
                reject(ErrorKind::resource_limit, "sparse quantizer budget exceeded");
        }
        validate_entry(next, raw_regrets.size());
        const auto nonzero = [](const auto& x) { return x != 0; };
        const bool retain_regrets = std::any_of(next.regrets.begin(), next.regrets.end(), nonzero);
        const bool retain_averages = (omit || !retain_regrets) &&
            std::any_of(next.averages.begin(), next.averages.end(), nonzero);
        if (omit) {
            if (!retain_regrets) next.regrets.clear();
            if (!retain_averages) next.averages.clear();
        }
#ifdef OPENPOKER_ROLE_STAGE_DIAGNOSTICS
        virtual_role_stage_diagnostics::mark(virtual_role_stage_diagnostics::Boundary::update_checked);
#endif
        if (retain_regrets || retain_averages) {
            const auto payload = next.payload_bits;
            const auto counts = next.cells();
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
            if(cold_) {
                charge_codec(cold_codec_work);
                cold_->stage(seen->second.shape,encode_cold(seen->second.shape,next));
                if(old) {
                    cold_projection_.payload-=old_payload;
                    cold_projection_.cells=cold_projection_.cells-old_cells;
                } else {++cold_projection_.rows;cold_projection_.slots+=actions;}
                cold_projection_.payload+=payload;cold_projection_.cells=cold_projection_.cells+counts;
                ++cold_pending_rows_;
            }else
#endif
            {
                auto [pending, inserted] = pending_.emplace(id, std::move(next));
                if (!inserted) reject(ErrorKind::duplicate_stage, "duplicate pending sparse row");
            }
            pending_payload_bits_ += payload;
            pending_slots_ += actions;
            if (typed) pending_cells_ = pending_cells_ + counts;
        }
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
        else if(cold_) {
            // The bounded role contract has monotone average masses and
            // centered signed regret increments. Fail closed rather than
            // silently changing the legacy retained-row semantics.
            if(old)reject(ErrorKind::arithmetic,"previously retained cold row became empty");
            cold_->stage(seen->second.shape,std::nullopt);
        }
#endif
#ifdef OPENPOKER_ROLE_COLD_FRESH_AVERAGE_FAST
        }
#endif
#ifdef OPENPOKER_ROLE_COLD_STAGE_LEASE_MARK
        if(mark_existing)seen->second.staged=true;
        else
#endif
            staged_ids_.emplace_hint(staged_position, id, Seen{raw_regrets.size(), 2});
        ++epoch_stage_rows_; epoch_stage_slots_ += raw_regrets.size();
        ++receipt_.staged_rows; receipt_.staged_slots += raw_regrets.size();
        pending_ready_ = true;
        refresh_receipt();
        receipt_.peak_payload_bits = std::max(receipt_.peak_payload_bits,
            current_payload_bits_ + pending_payload_bits_ +
            2'048 * (lease.observed_.size() + staged_count()));
        const auto active_entries = current_count() + pending_count() +
            staged_count() + lease.observed_.size();
        if (active_entries > forecast_.entries || active_entries > limits_.max_entries ||
            receipt_.peak_payload_bits > limits_.max_payload_bits)
            reject(ErrorKind::resource_limit, "sparse active storage reservation exceeded");
    } catch (...) { poisoned_ = true; throw; }
}

inline void Store::commit_impl() {
    try {
        if (!pending_ready_ || committed_epochs_ >= limits_.max_epochs || !staged_count())
            reject(ErrorKind::epoch_limit, "sparse commit requires a staged complete epoch");
        const bool typed = limits_.max_epochs==role_five_epochs || budgeted(limits_);
        charge(2'048 + pending_count() *
            (256 + row_map_work(limits_.max_rows_touched) + 32 * action_limit + 128 + (typed ? typed_commit_row_work : 0)) +
            staged_count() * 128);
        // Inspect only staged rows. Maintained payload/slot counters make this
        // projection independent of the size of the full current strategy.
        std::size_t projected_rows = current_count();
        std::size_t projected_slots = current_slots_;
        std::size_t projected_payload = current_payload_bits_;
        auto projected_cells = receipt_.committed_cells + pending_cells_;
        for (const auto& [id, entry] : pending_) {
            const auto actions = entry.actions();
            validate_entry(entry, actions);
            const auto found = current_.find(id);
            if (found == current_.end()) {
                ++projected_rows;
                projected_slots += actions;
                projected_payload += entry.payload_bits;
            } else {
                projected_slots -= found->second.actions();
                projected_slots += actions;
                projected_payload -= found->second.payload_bits;
                projected_payload += entry.payload_bits;
                if (typed) projected_cells = projected_cells - found->second.cells();
            }
        }
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
        if(cold_) {
            if(!current_.empty() || !pending_.empty() || cold_->receipt().staged!=receipt_.staged_rows)
                reject(ErrorKind::arithmetic,"cold backing stage census mismatch");
            projected_rows=cold_projection_.rows;projected_slots=cold_projection_.slots;
            projected_payload=cold_projection_.payload;projected_cells=cold_projection_.cells;
        }
#endif
        const auto transient_payload = current_payload_bits_ + pending_payload_bits_ +
            2'048 * staged_count();
        receipt_.peak_payload_bits = std::max(receipt_.peak_payload_bits, transient_payload);
        if (projected_rows > persistent_row_limit(limits_) || projected_slots > persistent_slot_limit(limits_) ||
            (typed && !projected_cells.fits(typed_committed_limit())) ||
            projected_rows + pending_count() + staged_count() > forecast_.entries ||
            projected_payload > limits_.max_payload_bits || transient_payload > limits_.max_payload_bits ||
            receipt_.work + receipt_.quantizer_work > limits_.max_work ||
            receipt_.work + receipt_.quantizer_work > forecast_.component_work)
            reject(ErrorKind::resource_limit, "sparse next image exceeds its admission before publication");
#ifdef OPENPOKER_ROLE_COLD_STORE_BACKING
        if(cold_) {
#ifdef OPENPOKER_ROLE_PAGED_COLD_TRAINING
            cold_->commit({projected_rows,projected_slots,projected_payload,
                projected_cells.regrets,projected_cells.averages,projected_cells.policies});
#else
            cold_->commit(projected_rows);
#endif
            cold_pending_rows_=0;
        }
        else
#endif
        {
        static_assert(noexcept(std::declval<RowId>() < std::declval<RowId>()));
        for (auto it = pending_.begin(); it != pending_.end(); ++it) {
            const auto found = current_.find(it->first);
            if (found != current_.end()) {
                found->second.swap(it->second);
            }
        }
        current_.merge(pending_); // existing collisions retain old entries in pending_
        }
        current_payload_bits_ = projected_payload;
        current_slots_ = projected_slots;
        pending_payload_bits_ = 0;
        pending_slots_ = 0;
        receipt_.committed_cells = projected_cells;
        pending_cells_ = {};
        ++committed_epochs_; ++receipt_.commits;
        pending_.clear(); staged_ids_.clear(); pending_ready_ = false;
        refresh_receipt();
    } catch (...) { poisoned_ = true; throw; }
}

} // namespace openpoker::virtual_sparse_strategy_epoch
