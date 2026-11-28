// Synthetic review fixture. Not a production transport implementation.
#pragma once
#include <cstdint>
#include <functional>
#include <utility>
#include <vector>

class Transport {
 public:
  // Contract: snapshot bytes at submit; caller may reuse input immediately.
  // complete() later delivers that snapshot, then releases internal storage.
  void submit(const std::vector<std::uint8_t>& input) { owned_ = input; }
  void complete(const std::function<void(const std::vector<std::uint8_t>&)>& sink) {
    auto payload = std::move(owned_);
    sink(payload);
  }
 private:
  std::vector<std::uint8_t> owned_;
};
