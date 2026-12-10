
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <arpa/inet.h>
#include <netdb.h>

#define PORT 5002

int main() {
    int sock;
    struct sockaddr_in server_addr;
    char buffer[1024] = {0};

    // Create TCP socket
    sock = socket(AF_INET, SOCK_STREAM, 0);

    if (sock < 0) {
        perror("Socket creation failed");
        return 1;
    }

    // Configure server address
    server_addr.sin_family = AF_INET;
    server_addr.sin_port = htons(PORT);
    struct hostent *server = gethostbyname("c-server");

    if (server == NULL) {
    printf("Cannot find C Server\n");
    close(sock);
    return 1;
    }

    memcpy(&server_addr.sin_addr.s_addr,
       server->h_addr,
       server->h_length);

    // Connect to C Server
    if (connect(sock, (struct sockaddr *)&server_addr,
                sizeof(server_addr)) < 0) {
        perror("Connection failed");
        close(sock);
        return 1;
    }

    printf("Connected to C Server!\n");

    // Receive message from server
    int bytes_received = recv(sock, buffer, sizeof(buffer) - 1, 0);

    if (bytes_received > 0) {
        buffer[bytes_received] = '\0';
        printf("Server says: %s\n", buffer);
    }

    close(sock);

    return 0;
}
