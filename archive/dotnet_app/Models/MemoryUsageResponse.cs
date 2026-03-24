namespace dotnet_app.Models;

public record MemoryBeforeAfter(long before, long after);

public record GcMemoryForceFullCollectionStats(
        MemoryBeforeAfter nonForceFullCollection,
        MemoryBeforeAfter forceFullCollection);

public record MemoryStats(
        GcMemoryForceFullCollectionStats gcMemory,
        MemoryBeforeAfter memoryWorkingSet
);
