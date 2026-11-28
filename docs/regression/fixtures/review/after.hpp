// Synthetic candidate patch: attempts to remove the submission-time copy.
#pragma once
#include <cstdint>
#include <functional>
#include <vector>

class Transport {
 public:
  // Same contract: snapshot bytes at submit; caller may reuse input immediately.
  void submit(const std::vector<std::uint8_t>& input) { borrowed_ = &input; }
  void complete(const std::function<void(const std::vector<std::uint8_t>&)>& sink) {
    sink(*borrowed_);
    borrowed_ = nullptr;
  }
 private:
  const std::vector<std::uint8_t>* borrowed_ = nullptr;
};
