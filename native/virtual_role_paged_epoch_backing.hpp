#pragma once

// Isolated authenticated continuation backing for the native role Store.
#include "virtual_role_root_trusted_snapshot.hpp"

namespace openpoker::virtual_role_paged_epoch_backing {
namespace snap = virtual_role_root_trusted_snapshot;
namespace cold = virtual_role_cold_rows;
namespace a = virtual_role_addressed_page_log;
namespace p = virtual_role_authenticated_pages;
namespace cow = virtual_role_authenticated_page_cow;
using p::Word;
using p::require;

class Owner final {
    struct Observation {
        cold::Shape shape{};
        p::Aggregate prior{};
        bool staged = false;
    };

    static constexpr auto epoch_capacity = cow::changes_cap;
    static constexpr auto record_capacity = std::tuple_size_v<decltype(a::Result::record)>;
    a::Owner pages_;
    virtual_dyadic_history::History* history_ = nullptr;
    std::array<Observation, epoch_capacity> observed_{};
    std::array<p::Entry, epoch_capacity> changes_{};
    std::array<unsigned char, epoch_capacity * record_capacity> records_{};
    cold::Receipt receipt_{};
    p::Aggregate projected_{};
    std::size_t observations_ = 0, changes_count_ = 0, record_bytes_ = 0;
    Word epoch_ = 0, history_work_ = 0, history_budget_ = 0;
    bool failed_ = false;

public:
    class Admission final {
        friend class Owner;
        a::Generation generation_;
        p::Hash digest_;
        Admission(a::Generation generation, p::Hash digest) : generation_(generation), digest_(digest) {}
    public:
        [[nodiscard]] const a::Generation& generation() const noexcept { return generation_; }
    };

    static Admission authenticate(const std::filesystem::path& prior, const snap::Trust& trust) {
        require(trust.epoch == 32 && std::filesystem::is_directory(prior) && !std::filesystem::is_symlink(prior),
            "paged role training exact immutable T32 predecessor");
        std::array<unsigned char, snap::envelope_size> raw{};
        p::read_file(prior / "current.root.bin", raw, raw.size());
        const auto generation = a::parse_frame(p::Bytes(raw).first(a::frame_bytes), trust.generation,
            trust.identity, trust.epoch, a::row_log_cap, a::page_log_cap);
        snap::verify_certificate(p::Bytes(raw).subspan(a::frame_bytes), generation, trust);
        return Admission(generation, trust.generation);
    }

private:
    void require_active() const {
        require(!failed_ && epoch_ != 0, "paged role training active epoch required");
    }

    auto observation(const cold::Shape& shape) {
        return std::find_if(observed_.begin(), observed_.begin() + observations_, [&](const Observation& entry) {
            return cold::key(entry.shape) == cold::key(shape);
        });
    }

public:
    Owner(const std::filesystem::path& prior, const std::filesystem::path& staging, const Admission& admitted)
        : pages_(prior, staging, admitted.generation_.identity, admitted.digest_, a::FrameStorage::packed_suffix) {
        const auto& initial = pages_.generation();
        require(initial == admitted.generation_, "paged role training exact certificate-admitted generation");
        receipt_.visible = initial.root.base.aggregate[1];
        receipt_.directory = receipt_.peak_directory = initial.root.base.aggregate[0];
        receipt_.file_extent = initial.rows;
    }

    [[nodiscard]] bool failed() const noexcept { return failed_; }
    [[nodiscard]] const cold::Receipt& receipt() const noexcept { return receipt_; }
    [[nodiscard]] const a::Generation& generation() const noexcept { return pages_.generation(); }
    [[nodiscard]] const a::Receipt& physical_receipt() const { return pages_.receipt(); }
    [[nodiscard]] Word history_work() const noexcept { return history_work_; }

    void bind_history(virtual_dyadic_history::History& history, Word budget) {
        require(!history_ && !failed_ && budget > 0, "paged role training bind admitted History once");
        history_ = &history;
        history_budget_ = budget;
    }

    void begin(Word epoch) try {
        require(!failed_ && history_ && !epoch_ && epoch == pages_.generation().epoch + 1 && epoch <= 48,
            "paged role training exact next epoch");
        epoch_ = epoch;
        observations_ = changes_count_ = record_bytes_ = 0;
        projected_ = pages_.generation().root.base.aggregate;
    } catch (...) {
        failed_ = true;
        throw;
    }

    std::optional<cold::Record> lookup(const cold::Shape& shape) try {
        require_active();
        require(observations_ < observed_.size() && observation(shape) == observed_.begin() + observations_,
            "paged role training bounded unique Stage lookup");
        const Word before = history_->receipt().work;
        const auto cursor = history_->replay_decision_cursor(shape.ordinal);
        const auto info = history_->decision_key(cursor);
        const Word work = history_->receipt().work - before;
        require(work <= history_budget_ - history_work_ && info.ordinal == shape.ordinal &&
            info.actor == shape.actor && info.source == shape.source && info.actions == shape.actions,
            "paged role training admitted exact Stage History identity");
        history_work_ += work;
        const auto prior = pages_.lookup(p::key(shape));
        require(!prior.entry || prior.entry->shape == shape, "paged role training exact touched descriptor");
        observed_[observations_++] = {shape, prior.entry ? prior.entry->aggregate() : p::Aggregate{}, false};
        ++receipt_.lookups;
        if (!prior.size) {
            ++receipt_.misses;
            return std::nullopt;
        }
        cold::Record record{};
        std::copy_n(prior.record.begin(), prior.size, record.begin());
        cold::compact::unpack(record, prior.size);
        ++receipt_.hits;
        ++receipt_.reads;
        receipt_.read_bytes += prior.size;
        return record;
    } catch (...) {
        failed_ = true;
        throw;
    }

    void stage(const cold::Shape& shape, std::optional<cold::Record> next) try {
        require_active();
        const auto old = observation(shape);
        require(changes_count_ < changes_.size() && old != observed_.begin() + observations_ &&
            old->shape == shape && !old->staged, "paged role training Stage requires one exact prior lookup");
        std::array<unsigned char, p::leaf_bytes> wire{};
        const std::array<Word, 5> identity{shape.actor, shape.holding, shape.ordinal, shape.source, shape.actions};
        for (std::size_t i = 0; i < identity.size(); ++i) cow::set_word(wire, 8 * i, identity[i]);
        if (next) {
            cold::validate_record(*next, shape, epoch_, 1326);
            cold::ReopenCensus census{};
            cold::accumulate_reopen_census(census, *next, shape);
            const auto size = cold::compact::pack(*next, static_cast<std::size_t>(shape.actions));
            require(size <= record_capacity && size <= records_.size() - record_bytes_,
                "paged role training bounded row segment");
            const auto bytes = p::Bytes(*next).first(size);
            cow::set_word(wire, 40, pages_.generation().rows + record_bytes_);
            cow::set_word(wire, 48, size);
            cow::set_word(wire, 56, 1);
            cow::set_bytes(wire, 64, p::hash(bytes, p::row_domain));
            cow::set_word(wire, 96, census.payload_bits);
            cow::set_word(wire, 104, census.regret_cells);
            cow::set_word(wire, 112, census.average_cells);
            cow::set_word(wire, 120, census.policy_cells);
            std::copy(bytes.begin(), bytes.end(), records_.begin() + record_bytes_);
            record_bytes_ += size;
        }
        const auto entry = p::read_entry(wire, 0);
        for (std::size_t i = 0; i < projected_.size(); ++i) {
            require(projected_[i] >= old->prior[i], "paged role training prior census subtraction");
            projected_[i] -= old->prior[i];
        }
        projected_ = p::add(projected_, entry.aggregate());
        changes_[changes_count_++] = entry;
        old->staged = true;
        ++receipt_.staged;
        receipt_.peak_pending = std::max(receipt_.peak_pending, Word(changes_count_));
    } catch (...) {
        failed_ = true;
        throw;
    }

    void commit(const std::array<Word, 6>& logical) try {
        require_active();
        require(changes_count_ != 0 && changes_count_ == observations_ &&
            std::equal(logical.begin(), logical.end(), projected_.begin() + 1),
            "paged role training exact projected numerical census");
        p::valid_aggregate(projected_);
        require(projected_[2] <= snap::live_slot_cap, "paged role training bounded projected live slots");
        auto changes = std::span(changes_).first(changes_count_);
        std::sort(changes.begin(), changes.end(), [](const auto& left, const auto& right) {
            return left.packed < right.packed;
        });
        pages_.advance(epoch_, changes, p::Bytes(records_).first(record_bytes_));
        const auto& next = pages_.generation();
        require(next.root.base.aggregate == projected_, "paged role training exact successor root census");
        receipt_.directory = projected_[0];
        receipt_.peak_directory = std::max(receipt_.peak_directory, receipt_.directory);
        receipt_.visible = projected_[1];
        receipt_.file_extent = next.rows;
        ++receipt_.commits;
        epoch_ = 0;
    } catch (...) {
        failed_ = true;
        throw;
    }
};

static_assert(sizeof(Owner) <= 80 * 1024, "paged role training bounded backing and Stage scratch");

}
