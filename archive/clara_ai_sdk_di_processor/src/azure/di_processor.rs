use pyo3::prelude::*;
use pyo3::wrap_pyfunction;
use pyo3_asyncio::tokio::future_into_py;
use serde_json::Value;
use tokio::time::sleep;
use std::time::Duration;

use super::content_extraction_service::extract_essentials;

#[pyfunction]
fn async_extract_essentials<'a>(
    py: Python<'a>,
    api_url: &str,
    api_key: &str,
    file_bytes: &[u8],
) -> PyResult<&'a PyAny> {
    let api_url = api_url.to_string();
    let api_key = api_key.to_string();
    let file_bytes = file_bytes.to_vec();
    
    future_into_py(py, async move {
        match extract_essentials(api_url, 
                api_key, file_bytes, "file.pdf".to_string()).await{
            Ok(Some(res)) =>  Ok(serde_json::to_string(&res).unwrap()),
            Ok(None) =>  Err(PyErr::new::<pyo3::exceptions::PyException, _>("No Response")),
            Err(err) => Err(PyErr::new::<pyo3::exceptions::PyException, _>(err.to_string()))
        }
    })
}

#[pymodule]
pub fn di_processor(_py: Python, module: &PyModule) -> PyResult<()> {
    module.add_wrapped(wrap_pyfunction!(async_extract_essentials))?;
    Ok(())
}