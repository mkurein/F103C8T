// memory.x comes from embassy-stm32 (feature "memory-x") for the chosen chip;
// cortex-m-rt's link.x pulls it in.
fn main() {
    println!("cargo:rustc-link-arg-bins=-Tlink.x");
    println!("cargo:rustc-link-arg-bins=--nmagic");
}
