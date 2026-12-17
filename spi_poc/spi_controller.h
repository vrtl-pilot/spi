#pragma once
#include <cstdint>
#include <vector>
class ISpiDriver {
public:
 virtual ~ISpiDriver() = default;
 virtual bool transmit(
 const std::vector<uint8_t>& tx,
 std::vector<uint8_t>& rx) = 0;
};
class SpiController {
public:
 explicit SpiController(ISpiDriver& driver);
 bool writeRegister(uint8_t address, uint8_t value);
 bool readRegister(uint8_t address, uint8_t& value);
private:
 ISpiDriver& driver_;
};