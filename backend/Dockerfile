FROM rust:1-slim-bookworm AS build
WORKDIR /app
COPY Cargo.toml Cargo.lock ./
COPY src ./src
COPY migrations ./migrations
# Las cachés evitan recompilar las dependencias en cada cambio de código.
RUN --mount=type=cache,target=/usr/local/cargo/registry \
    --mount=type=cache,target=/app/target \
    cargo build --release --locked && cp target/release/trineo-rush-backend /server

FROM debian:bookworm-slim
COPY --from=build /server /usr/local/bin/server
USER nobody
EXPOSE 8080
CMD ["server"]
