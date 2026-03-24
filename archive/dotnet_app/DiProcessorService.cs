using Json = System.Text.Json;
using SysRuntime = System.Runtime;
using Models = dotnet_app.Models;

namespace dotnet_app;


public class DiProcessorService
{
    private readonly HttpClient httpClient;
    private readonly ILogger<DiProcessorService> logger;

    public DiProcessorService(HttpClient httpClient, ILogger<DiProcessorService> logger)
    {
        this.httpClient = httpClient;
        this.logger = logger;
    }

    public async Task<Models::AnalyzedResultEssentials?> ExtractEssentialsAsync(string apiEndpoint, string apiKey,
        Stream fileStream)
    {
        this.httpClient.DefaultRequestHeaders.Add("Ocp-Apim-Subscription-Key", apiKey);

        HttpResponseMessage? response = null;
        HttpResponseMessage? pollResponse = null;
        fileStream.Position = 0;
        try
        {
            using (var content = new StreamContent(fileStream))
            {
                content.Headers.Add("Ocp-Apim-Subscription-Key", apiKey);
                content.Headers.Add("Content-Type", "application/octet-stream");
                response = await this.httpClient.PostAsync(apiEndpoint, content);
            }

            fileStream.Dispose();

            if (!response.IsSuccessStatusCode)
            {
                string errorMsg = await response.Content.ReadAsStringAsync();
                this.logger.LogError($"Response: {errorMsg}");
                response.EnsureSuccessStatusCode();
            }

            this.logger.LogInformation("Polling DI result...");
            const int timeoutSeconds = 120;
            const int pollingIntervalSeconds = 5;

            string operationLocation = response.Headers.GetValues("Operation-Location").First();
            if (string.IsNullOrEmpty(operationLocation))
            {
                throw new InvalidOperationException("Operation location not found in response headers.");
            }

            response.Dispose();
            var startTime = DateTime.Now;
            var attempts = 120;
            while (attempts > 0)
            {
                var elapsedTime = DateTime.Now - startTime;
                this.logger.LogInformation("Waiting for service response");
                if (elapsedTime.TotalSeconds > timeoutSeconds)
                {
                    throw new TimeoutException($"Operation timed out after {timeoutSeconds} seconds.");
                }

                pollResponse = await this.httpClient.GetAsync(operationLocation);
                if (!pollResponse.IsSuccessStatusCode)
                {
                    string pollErrorMsg = await pollResponse.Content.ReadAsStringAsync();
                    this.logger.LogInformation($"Response: {pollErrorMsg}");
                    pollResponse.EnsureSuccessStatusCode();
                }

                byte[] respBytes = await pollResponse.Content.ReadAsByteArrayAsync();
                Models::AnalyzedResultStatus? result = Json::JsonSerializer.Deserialize<Models::AnalyzedResultStatus>(respBytes);
                if (respBytes.Length > 10_000_000)
                {
                    respBytes = null;
                    SysRuntime::GCSettings.LargeObjectHeapCompactionMode =
                        SysRuntime::GCLargeObjectHeapCompactionMode.CompactOnce;
                    GC.Collect();
                    // GC.Collect(GC.MaxGeneration, GCCollectionMode.Forced, true, true);
                }
                pollResponse.Dispose();

                if (result == null) return null;

                if (result.status == "succeeded")
                {
                    this.logger.LogInformation($"Request result is ready after {elapsedTime.TotalSeconds} seconds.");
                    return result.analyzeResult;
                }
                else if (result.status == "failed")
                {
                    this.logger.LogError($"Request failed. Reason: {result}");
                    throw new InvalidOperationException("Request failed.");
                }

                await Task.Delay(pollingIntervalSeconds * 1000);
                attempts -= 1;
            }
        }
        finally
        {
            if (response != null) response.Dispose();
            if (pollResponse != null) pollResponse.Dispose();
        }

        throw new TimeoutException("Operation did not complete within the allotted attempts.");
    }
}