use pyo3::prelude::*;
use pyo3::wrap_pymodule;

pub mod azure;
use azure::azure as azure_mod;

#[pymodule]
fn clara_ai_rs(_py: Python, module: &PyModule) -> PyResult<()> {
    module.add_wrapped(wrap_pymodule!(azure_mod))?;
    Ok(())
}
