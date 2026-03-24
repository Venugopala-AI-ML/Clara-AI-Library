namespace dotnet_app.Models;

public record ApiResponse<T>(T? data = default, string? message = null, bool success = true);