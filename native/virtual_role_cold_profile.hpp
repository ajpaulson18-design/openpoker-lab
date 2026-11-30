#pragma once
// Opt-in closed diagnostic. No observer or clock calls in ordinary builds.
#include <array>
#include <chrono>
#include <cstddef>
#include <cstdint>

namespace openpoker::virtual_role_cold_profile {
enum class Phase:std::size_t {read_io,validate,write_io,flush,policy,decode,encode,count};
inline constexpr auto count=static_cast<std::size_t>(Phase::count);
struct Recorder {
    std::array<std::uint64_t,count> calls{},nanoseconds{};
};
inline thread_local Recorder* active=nullptr;
class Scope final {
    Recorder* prior_;
public:
    explicit Scope(Recorder* r):prior_(active){active=r;}
    ~Scope(){active=prior_;}
    Scope(const Scope&)=delete;Scope& operator=(const Scope&)=delete;
};
class Measure final {
    using Clock=std::chrono::steady_clock;
    Recorder* r_;
    std::size_t i_;
    Clock::time_point start_;
public:
    explicit Measure(Phase p):r_(active),i_(static_cast<std::size_t>(p)),
        start_(r_?Clock::now():Clock::time_point{}){}
    ~Measure(){
        if(r_) {
            ++r_->calls[i_];
            r_->nanoseconds[i_]+=static_cast<std::uint64_t>(
                std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start_).count());
        }
    }
    Measure(const Measure&)=delete;Measure& operator=(const Measure&)=delete;
};
}
