FROM eclipse-temurin:21-jdk@sha256:928e6025be4491872ec701d072bf7a0699a91555b7a346b02b54f3729d832bea AS build
WORKDIR /workspace/apps/core
COPY apps/core/build.gradle.kts apps/core/settings.gradle.kts apps/core/gradlew ./
COPY apps/core/gradle ./gradle
COPY apps/core/src ./src
RUN sh ./gradlew --no-daemon bootJar

FROM eclipse-temurin:21-jre-alpine@sha256:5d7689f47d670aca766b9503a70bccc2d73b4eb9221ae8f714ae958313c4ce70
RUN addgroup -S spring && adduser -S -G spring spring
WORKDIR /workspace/apps/core
COPY --from=build /workspace/apps/core/build/libs/*.jar /app/application.jar
COPY configs/shared /workspace/configs/shared
COPY database/migrations /workspace/database/migrations
USER spring:spring
EXPOSE 8080
ENTRYPOINT ["java", "-jar", "/app/application.jar"]
