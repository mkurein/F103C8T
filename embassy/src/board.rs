//! STM32F103 clocks, register addresses and peripheral definitions.

mod chip {
    pub const SYSCLK_MHZ: u32 = 72;
    pub const RCC_CSR: usize = 0x4002_1024;
    pub const RCC_APB1ENR: usize = 0x4002_101C;
    pub const EXTI: usize = 0x4001_0400;
    pub const GPIOC: usize = 0x4001_1000;
    pub const GPIO_ODR: usize = 0x0C;
    pub const GPIO_BSRR: usize = 0x10;
    pub const USART1: usize = 0x4001_3800;
    pub const LOG_USART: usize = 0x4000_4800; // USART3, TX PB10
    /// DBGMCU_CR bit 8 DBG_IWDG_STOP: a breakpoint does not let the watchdog fire
    pub const DBG_IWDG: (usize, u32) = (0xE004_2004, 1 << 8);
}

pub use chip::*;

pub const PWR_CR: usize = 0x4000_7000;
pub const IWDG: usize = 0x4000_3000;

#[inline(always)]
pub fn rd(addr: usize) -> u32 {
    unsafe { core::ptr::read_volatile(addr as *const u32) }
}

#[inline(always)]
pub fn wr(addr: usize, v: u32) {
    unsafe { core::ptr::write_volatile(addr as *mut u32, v) }
}

#[inline(always)]
pub fn modify(addr: usize, f: impl FnOnce(u32) -> u32) {
    wr(addr, f(rd(addr)));
}

/// PC13: on-board LED, active-low on both boards.
pub fn led_odr() -> u8 {
    ((rd(GPIOC + GPIO_ODR) >> 13) & 1) as u8
}

pub fn led_set(odr_high: bool) {
    wr(GPIOC + GPIO_BSRR, if odr_high { 1 << 13 } else { 1 << (13 + 16) });
}

pub fn led_toggle() {
    let critical = cortex_m::register::primask::read();
    cortex_m::interrupt::disable();
    led_set(led_odr() == 0);
    if critical.is_active() {
        unsafe { cortex_m::interrupt::enable() };
    }
}

/// PC15 toggles on every frame (scope probe), as in app.c.
pub fn activity_toggle() {
    let high = (rd(GPIOC + GPIO_ODR) >> 15) & 1 != 0;
    wr(GPIOC + GPIO_BSRR, if high { 1 << (15 + 16) } else { 1 << 15 });
}

/// Same clocks as SystemClock_Config() of the C builds.
pub fn clocks() -> embassy_stm32::Config {
    use embassy_stm32::rcc::*;
    use embassy_stm32::time::Hertz;
    let mut c = embassy_stm32::Config::default();
    c.rcc.hse = Some(Hse { freq: Hertz(8_000_000), mode: HseMode::Oscillator });
    c.rcc.pll = Some(Pll { src: PllSource::HSE, prediv: PllPreDiv::DIV1, mul: PllMul::MUL9 });
    c.rcc.sys = Sysclk::PLL1_P;
    c.rcc.ahb_pre = AHBPrescaler::DIV1;
    c.rcc.apb1_pre = APBPrescaler::DIV2;
    c.rcc.apb2_pre = APBPrescaler::DIV1;
    c
}
