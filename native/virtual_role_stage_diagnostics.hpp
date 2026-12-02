#pragma once
// Bounded observer for the expanded T56 numerical Stage path.
#include <array>
#include <chrono>
#include <cstddef>
#include <cstdint>
#include <ostream>
#include <stdexcept>

namespace openpoker::virtual_role_stage_diagnostics {
inline constexpr std::size_t epochs=56, stride=8, max_rows=1600, max_epoch_rows=203;
inline constexpr std::size_t phases=6, max_samples=max_rows/stride+epochs;
inline constexpr std::uint64_t work=1'000'000, entries=4096, payload_bits=262144, output_bytes=32768;
inline constexpr std::uint64_t maximum_ns=120000000000ULL;
static_assert(32*8*max_rows+128*(phases+1)*max_samples+8*output_bytes<=work);
static_assert(117*max_samples+256<=output_bytes);

using Clock=std::chrono::steady_clock;
enum class Boundary : std::size_t { facade=1, store, frozen, raw_checked, update_checked, end };

inline void require(bool valid,const char* message) {
    if (!valid) throw std::logic_error(message);
}

struct Sample {
    std::array<std::uint64_t,phases> duration{};
    std::uint64_t start=0;
    std::size_t epoch=0, row=0, kind=0, actions=0;
};

class Recorder final {
    Clock::time_point origin_;
    std::array<Sample,max_samples> samples_{};
    std::size_t epoch_=0, row_=0, rows_=0, sampled_=0, next_=0;
    std::uint64_t last_=0;

    std::uint64_t now() const {
        const auto ns=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-origin_).count();
        require(ns>=0 && static_cast<std::uint64_t>(ns)>=last_ &&
            static_cast<std::uint64_t>(ns)<=maximum_ns,"Stage observer clock bounds");
        return static_cast<std::uint64_t>(ns);
    }
public:
    explicit Recorder(Clock::time_point origin):origin_(origin) {}
    [[nodiscard]] bool sampling() const { return next_!=0; }

    void begin_epoch() {
        require(!sampling() && (!epoch_ || row_>0) && epoch_<epochs,"Stage observer epoch order");
        ++epoch_;
        row_=0;
    }
    void begin_row(std::size_t actions) {
        require(!sampling() && epoch_ && row_<max_epoch_rows && rows_<max_rows &&
            actions>=2 && actions<=4,"Stage observer row extent");
        const auto position=row_++;
        ++rows_;
        if (position%stride!=(epoch_-1)%stride) return;
        require(sampled_<samples_.size(),"Stage observer sample capacity");
        auto& sample=samples_[sampled_];
        sample.epoch=epoch_;
        sample.row=position;
        sample.actions=actions;
        last_=sample.start=now();
        next_=1;
    }
    void mark(Boundary boundary) {
        require(next_ && static_cast<std::size_t>(boundary)==next_,"Stage observer boundary order");
        const auto ns=now();
        samples_[sampled_].duration[next_-1]=ns-last_;
        last_=ns;
        if (boundary==Boundary::end) {
            ++sampled_;
            next_=0;
        } else ++next_;
    }
    void classify(bool retained,bool regret,bool average) {
        samples_[sampled_].kind=4*static_cast<std::size_t>(retained)+2*static_cast<std::size_t>(regret)+
            static_cast<std::size_t>(average);
        mark(Boundary::raw_checked);
    }
    void emit(std::ostream& out,std::uint64_t walk,std::size_t staged_rows) const {
        require(!sampling() && epoch_==epochs && row_ && rows_==staged_rows &&
            sampled_ && last_<=walk && walk<=maximum_ns,"Stage observer complete extent");
        out<<"ROLE_STAGE_SCOPE "<<epoch_<<' '<<stride<<' '<<rows_<<' '<<sampled_<<' '
           <<(phases+1)*sampled_<<' '<<walk<<'\n';
        for(std::size_t i=0;i<sampled_;++i) {
            const auto& v=samples_[i];
            out<<"ROLE_STAGE_ROW "<<v.epoch<<' '<<v.row<<' '<<v.kind<<' '<<v.actions<<' '<<v.start;
            for(auto ns:v.duration)out<<' '<<ns;
            out<<'\n';
        }
    }
};
static_assert(sizeof(Recorder)<payload_bits/8);
inline thread_local Recorder* active=nullptr;

class Scope final {
public:
    explicit Scope(Recorder* recorder) {
        require(active==nullptr,"Stage observer reentry");
        active=recorder;
    }
    ~Scope(){active=nullptr;}
    Scope(const Scope&)=delete;
    Scope& operator=(const Scope&)=delete;
};

inline void begin_epoch() { if (active) active->begin_epoch(); }
inline void begin_row(std::size_t actions) { if (active) active->begin_row(actions); }
inline void mark(Boundary boundary) { if (active && active->sampling()) active->mark(boundary); }
inline void classify(bool retained,bool regret,bool average) {
    if (active && active->sampling()) active->classify(retained,regret,average);
}
} // namespace openpoker::virtual_role_stage_diagnostics
