
FROM gcc:14

WORKDIR /app

RUN apt-get update && apt-get install -y \
    default-libmysqlclient-dev \
    && rm -rf /var/lib/apt/lists/*

COPY server.c .

RUN gcc server.c -o server -pthread -lmysqlclient

CMD ["./server"]

