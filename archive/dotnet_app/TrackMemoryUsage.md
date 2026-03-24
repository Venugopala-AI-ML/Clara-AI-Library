Setps:
- Install "dotnet-trace".
```shell
dotnet tool install -g dotnet-trace
```
- Get trace without object details:
```shell
dotnet collect -p {process-id} --duration 00:00:30
```
- Get trace with object details:
```shell
dotnet collect -p {process-id} --duration 00:00:30 --profile gc-verbose
```