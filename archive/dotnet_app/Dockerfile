FROM mcr.microsoft.com/dotnet/sdk:8.0 AS builder

# Copy everything
COPY ./Backend/dotnet_app /app/files/dotnet_app
WORKDIR /app/files/dotnet_app
# Restore as distinct layers
RUN dotnet restore
# Build and publish a release
RUN dotnet publish -c Release -o /app/files/dotnet_app/out --no-restore

# Build runtime image
FROM mcr.microsoft.com/dotnet/aspnet:8.0
    
WORKDIR /app
COPY --from=builder /app/files/dotnet_app/out .
RUN dir 
RUN ls
ENV ASPNETCORE_URLS=http://*:5000

ENV PORT 5000
ENV SSH_PORT 2222
EXPOSE 5000 2222
ENTRYPOINT ["dotnet", "dotnet_app.dll"]
