#if defined(OPENPOKER_ROLE_PROOF11_T56)
#error "full52 sampled profile requires the T32 lifetime"
#endif
#define OPENPOKER_ROLE_FULL52_SAMPLED
#define OPENPOKER_ROLE_PROOF11_SAMPLED
#define OPENPOKER_ROLE_PROOF11_EXPANDED
#define OPENPOKER_ROLE_COLD_COMPACT_APPEND
#define OPENPOKER_ROLE_COLD_SHARED_READS
#include "virtual_role_proof9_budget32_probe.cpp"
