use pyo3::prelude::*;
use pyo3::wrap_pymodule;

pub mod di_processor;
pub mod content_extraction_service;
use di_processor::di_processor as di_mod;

#[pymodule]
pub fn azure(_py: Python, module: &PyModule) -> PyResult<()> {
    module.add_wrapped(wrap_pymodule!(di_mod))?;
    Ok(())
}