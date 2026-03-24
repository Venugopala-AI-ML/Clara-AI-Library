using SysDiagnos = System.Diagnostics;
using Mvc = Microsoft.AspNetCore.Mvc;
using Models = dotnet_app.Models;
using SysRuntime = System.Runtime;

namespace dotnet_app;

[Mvc::ApiController]
[Mvc::RequestSizeLimit(100_000_000)]
[Mvc::Route("get-di-result")]
public class DiProcessorController : Mvc::ControllerBase
{
    private readonly DiProcessorService diProcessorService;
    private readonly ILogger<DiProcessorController> logger;

    public DiProcessorController(DiProcessorService diProcessorService, ILogger<DiProcessorController> logger)
    {
        this.diProcessorService = diProcessorService;
        this.logger = logger;
    }

    [Mvc::HttpPost("dotnet")]
    public async Task<Mvc::ActionResult<Models::AnalyzedResultEssentials?>> ExtractText(IFormFile file,
        [Mvc::FromForm(Name = "di_endpoint")] string diEndpoint, [Mvc::FromForm(Name = "di_key")] string diKey)
    {
        // Process the file
        Models::AnalyzedResultEssentials? result;
        using var fileStream = new MemoryStream();
        await file.CopyToAsync(fileStream);
        result =
            await this.diProcessorService.ExtractEssentialsAsync(diEndpoint, diKey, fileStream);
        return result;
    }

    [Mvc::HttpPost("run-gc")]
    public Mvc::ActionResult<Models::ApiResponse<Models::MemoryStats>> RunGc(int generation = -1, bool compact = true)
    {
        SysDiagnos::Process currentProcess = SysDiagnos::Process.GetCurrentProcess();
        long workingSetBefore = currentProcess.WorkingSet64;
        long gcMemoryBefore = GC.GetTotalMemory(false);
        long gcMemoryBeforeFc = GC.GetTotalMemory(true);
        this.logger.LogInformation("Memory used before collection:       {0:N0}",
            workingSetBefore);
        this.logger.LogInformation("Executing GC...");
        if (compact)
            SysRuntime::GCSettings.LargeObjectHeapCompactionMode =
                SysRuntime::GCLargeObjectHeapCompactionMode.CompactOnce;
        if (generation == -1) GC.Collect(GC.MaxGeneration, GCCollectionMode.Forced, true, true);
        else GC.Collect(generation);
        GC.WaitForPendingFinalizers();
        currentProcess.Refresh();
        long workingSetAfter = currentProcess.WorkingSet64;
        long gcMemoryAfter = GC.GetTotalMemory(false);
        long gcMemoryAfterFc = GC.GetTotalMemory(true);
        this.logger.LogInformation("Memory used after full collection:   {0:N0}",
            workingSetAfter);
        this.logger.LogInformation("Executing GC...Done");
        return new Models::ApiResponse<Models::MemoryStats>(
            new Models::MemoryStats(
                new Models::GcMemoryForceFullCollectionStats(
                    new Models::MemoryBeforeAfter(gcMemoryBefore, gcMemoryAfter),
                    new Models::MemoryBeforeAfter(gcMemoryBeforeFc, gcMemoryAfterFc)
                ), new Models.MemoryBeforeAfter(workingSetBefore, workingSetAfter)),
            "GC executed successfully"
        );
    }
}