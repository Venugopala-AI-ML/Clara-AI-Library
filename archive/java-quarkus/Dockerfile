# Stage 1: Build
FROM openjdk:24-jdk AS builder


# Copy your project files
COPY ./Backend/java-quarkus /app/files/java-quarkus

WORKDIR /app/files/java-quarkus

RUN chmod +x mvnw

RUN ./mvnw clean package

# Stage 2: Runtime
FROM openjdk:24-jdk
    
WORKDIR /app

COPY --from=builder /app/files/java-quarkus/target/java-quarkus-1.0.0-SNAPSHOT-runner.jar .

# Expose the port your app runs on
ENV PORT 5000
ENV SSH_PORT 2222

# Expose necessary ports
EXPOSE 5000 8265 2222

# Command to run your Python application
CMD ["java", "-jar", "java-quarkus-1.0.0-SNAPSHOT-runner.jar"]