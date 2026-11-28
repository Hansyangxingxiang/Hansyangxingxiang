// Compile with REVIEW_IMPL set to "before.hpp" or "after.hpp".
#include REVIEW_IMPL
#include <iostream>

int main() {
  Transport transport;
  std::vector<std::uint8_t> input{1, 2, 3};
  const auto expected = input;
  transport.submit(input);
  input.assign({9, 9, 9});  // Legal caller reuse, allocation stays alive.
  bool same = false;
  transport.complete([&](const auto& payload) { same = payload == expected; });
  std::cout << (same ? "snapshot preserved\n" : "snapshot contract violated\n");
  return same ? 0 : 1;
}
