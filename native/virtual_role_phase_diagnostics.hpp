#pragma once
// Fixed-size diagnostic only. A normal role target never includes these hooks.
#include <array>
#include <chrono>
#include <cstddef>
#include <cstdint>
#include <ostream>
#include <stdexcept>

namespace openpoker::virtual_role_phase_diagnostics {
#if defined(OPENPOKER_ROLE_PHASE_DIAGNOSTICS_T56)
inline constexpr std::size_t epochs=56, marks_per_epoch=10;
inline constexpr std::uint64_t work=131072, entries=1024, payload_bits=65536, output_bytes=12288;
#elif defined(OPENPOKER_ROLE_PHASE_DIAGNOSTICS_T16)
inline constexpr std::size_t epochs=16, marks_per_epoch=10;
inline constexpr std::uint64_t work=32768, entries=256, payload_bits=16384, output_bytes=4096;
#elif defined(OPENPOKER_ROLE_PHASE_DIAGNOSTICS_T32)
inline constexpr std::size_t epochs=32, marks_per_epoch=10;
inline constexpr std::uint64_t work=65536, entries=512, payload_bits=32768, output_bytes=8192;
#else
inline constexpr std::size_t epochs=5, marks_per_epoch=10;
inline constexpr std::uint64_t work=8192, entries=256, payload_bits=16384, output_bytes=4096;
#endif
inline constexpr std::uint64_t maximum_ns=120000000000ULL;
using Clock=std::chrono::steady_clock;
enum class Mark : std::size_t {
    world_begin,callback_begin,walk_begin,traversal_end,seal_end,
    stage_end,raw_end,commit_begin,commit_end,world_end
};
inline void require(bool valid,const char* message) {
    if (!valid) throw std::logic_error(message);
}
class Recorder final {
    Clock::time_point origin_{};
    std::array<std::array<std::uint64_t,marks_per_epoch>,epochs> marks_{};
    std::size_t count_=0;
    std::uint64_t last_=0;
    bool started_=false;
public:
    void start(Clock::time_point origin) {
        require(!started_,"role phase recorder reused");
        origin_=origin;started_=true;
    }
    void stamp(Mark mark) {
        require(started_ && count_<epochs*marks_per_epoch &&
            static_cast<std::size_t>(mark)==count_%marks_per_epoch,"role phase ordering or capacity");
        const auto value=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-origin_).count();
        require(value>=0 && static_cast<std::uint64_t>(value)>=last_ &&
            static_cast<std::uint64_t>(value)<=maximum_ns,"role phase clock bounds");
        last_=static_cast<std::uint64_t>(value);
        marks_[count_/marks_per_epoch][count_%marks_per_epoch]=last_;
        ++count_;
    }
    void emit(std::ostream& output,std::uint64_t whole_ns) const {
        require(started_ && count_==epochs*marks_per_epoch && last_<=whole_ns &&
            whole_ns>0 && whole_ns<=maximum_ns,"role phase complete clock census");
        output<<"ROLE_PHASE_SCOPE "<<epochs<<' '<<count_<<' '<<work<<' '<<entries<<' '<<payload_bits<<' '<<whole_ns<<'\n';
        for (std::size_t i=0;i<epochs;++i) {
            output<<"ROLE_PHASE_EPOCH "<<i+1;
            for (const auto value:marks_[i]) output<<' '<<value;
            output<<'\n';
        }
    }
};
#if defined(OPENPOKER_ROLE_PHASE_DIAGNOSTICS_T56)
static_assert(sizeof(Recorder)<=6144,"role T56 phase fixed diagnostic reservation");
#elif defined(OPENPOKER_ROLE_PHASE_DIAGNOSTICS_T16)
static_assert(sizeof(Recorder)<=2048,"role T16 phase fixed diagnostic reservation");
#elif defined(OPENPOKER_ROLE_PHASE_DIAGNOSTICS_T32)
static_assert(sizeof(Recorder)<=4096,"role T32 phase fixed diagnostic reservation");
#else
static_assert(sizeof(Recorder)<=2048,"role phase fixed diagnostic reservation");
#endif
inline thread_local Recorder* active=nullptr;
class Scope final {
public:
    explicit Scope(Recorder* recorder) {
        require(active==nullptr,"role phase observer reentry");active=recorder;
    }
    ~Scope(){active=nullptr;}
    Scope(const Scope&)=delete;
    Scope& operator=(const Scope&)=delete;
};
inline void mark(Mark value) {if (active) active->stamp(value);}
} // namespace openpoker::virtual_role_phase_diagnostics
