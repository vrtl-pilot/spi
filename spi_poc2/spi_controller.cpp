#include "spi_controller.h"
SpiController::SpiController(ISpiDriver& driver)
 : driver_(driver) {}
bool SpiController::writeRegister(
 uint8_t address, uint8_t value) {
 if (address > 0x7F) {
 return false;
 }
 std::vector<uint8_t> tx = {address, value};
 std::vector<uint8_t> rx;
 return driver_.transmit(tx, rx);
}
bool SpiController::readRegister(
 uint8_t address, uint8_t& value) {
 if (address > 0x7F) {
 return false;
 }
 std::vector<uint8_t> tx = {
 static_cast<uint8_t>(address | 0x80),
 0x00
 };
 std::vector<uint8_t> rx;
 if (!driver_.transmit(tx, rx)) {
 return false;
 }
 if (rx.size() != 2) {
 return false;
 }
 value = rx[1];
 return true;
}