FROM alpine:3.20

RUN apk add --no-cache gcc musl-dev
RUN adduser -D -u 10001 runner
USER runner
WORKDIR /work

