#ifndef UART_H
#define UART_H

#include <avr/io.h>

// Initialize UART
void InitUART(unsigned long BaudRate, unsigned char DataBits, unsigned char RX_Interrupt);

// Check if a character is ready
unsigned char CharReady();

// Read a character (blocking until received)
char ReadChar();

// Send a single character
void SendChar(char c);

// Send a null-terminated string
void SendString(const char* str);

// Convert integer to ASCII and send it
void SendInteger(int value);

#endif
