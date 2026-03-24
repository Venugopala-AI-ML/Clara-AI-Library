using Mvc = Microsoft.AspNetCore.Mvc;
using Models = dotnet_app.Models;

namespace dotnet_app;

[Mvc::ApiController]
[Mvc::Route("chatgpt/api")]
public class HealthCheckController : Mvc::ControllerBase
{

    [Mvc::HttpGet("health")]
    public Mvc::ActionResult<Models::ApiResponse<string>> HealthCheck()
    {
        return new Models::ApiResponse<string>(null, "Ok!");
    }

}