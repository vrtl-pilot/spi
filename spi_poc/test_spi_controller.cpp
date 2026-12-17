#include "spi_controller.h"
#include <gtest/gtest.h>
#include <gmock/gmock.h>
using ::testing::_;
using ::testing::Return;
using ::testing::StrictMock;
using ::testing::Invoke;
class MockSpiDriver : public ISpiDriver {
public:
 MOCK_METHOD(
 bool,
 transmit,
 (const std::vector<uint8_t>&,
 std::vector<uint8_t>&),
 (override));
};
// TC001: Verify correct SPI write frame
TEST(SpiControllerTest, WriteRegisterSuccess) {
 StrictMock<MockSpiDriver> mock;
 SpiController controller(mock);
 EXPECT_CALL(
 mock,
 transmit(
 std::vector<uint8_t>({0x10, 0x55}),
 _))
 .WillOnce(Invoke([](
    const std::vector<uint8_t>&,
    std::vector<uint8_t>& rx) {
    rx = {0x00, 0xAB};
    return true;
}));


 EXPECT_TRUE(controller.writeRegister(0x10, 0x55));
}
// TC002: Reject invalid register address
TEST(SpiControllerTest, InvalidAddress) {
 StrictMock<MockSpiDriver> mock;
 SpiController controller(mock);
 EXPECT_CALL(mock, transmit(_, _)).Times(0);
 EXPECT_FALSE(controller.writeRegister(0x80, 0x55));
}
// TC003: Handle SPI transmission failure
TEST(SpiControllerTest, TransmissionFailure) {
 StrictMock<MockSpiDriver> mock;
 SpiController controller(mock);
 EXPECT_CALL(
 mock,
 transmit(
 std::vector<uint8_t>({0x10, 0x55}),
 _))
 .WillOnce(Invoke([](
    const std::vector<uint8_t>&,
    std::vector<uint8_t>& rx) {
    rx = {0x00};
    return true;
}));
 EXPECT_FALSE(controller.writeRegister(0x10, 0x55));
}
// TC004: Read register successfully
TEST(SpiControllerTest, ReadRegisterSuccess) {
 StrictMock<MockSpiDriver> mock;
 SpiController controller(mock);
 EXPECT_CALL(
 mock,
 transmit(
 std::vector<uint8_t>({0x90, 0x00}),
 _))
 .WillOnce([](
 const std::vector<uint8_t>&,
 std::vector<uint8_t>& rx) {
 rx = {0x00, 0xAB};
 return true;
 });
 uint8_t value = 0;
 EXPECT_TRUE(controller.readRegister(0x10, value));
 EXPECT_EQ(value, 0xAB);
}
// TC005: Handle invalid SPI response
TEST(SpiControllerTest, InvalidResponse) {
 StrictMock<MockSpiDriver> mock;
 SpiController controller(mock);
 EXPECT_CALL(
 mock,
 transmit(
 std::vector<uint8_t>({0x90, 0x00}),
 _))
 .WillOnce([](
 const std::vector<uint8_t>&,
 std::vector<uint8_t>& rx) {
 rx = {0x00};
 return true;
 });
 uint8_t value = 0;
 EXPECT_FALSE(controller.readRegister(0x10, value));
}