#include <avr/io.h>
#include <stdlib.h>
#include "uart.h"

#define XTAL 16000000UL   // Clock signal af vores Mega 2560


void InitUART(unsigned long BaudRate, unsigned char DataBits, unsigned char RX_Interrupt)
{
    //Tjekker for grænserne for BaudRate og DataBits
    if (BaudRate < 300 || BaudRate > 115200) return;
    if (DataBits < 5 || DataBits > 8) return;

    //Beregn UBRR og sæt baud rate
    unsigned int ubrr = (XTAL / (16UL * BaudRate)) - 1;
    UBRR0 = ubrr;

    // Aktiver transmitter og modtager
    UCSR0B = (1 << RXEN0) | (1 << TXEN0);

    // FFrame format: ingen paritet, 1 stopbit, databit valgt via UCSZ00..UCSZ02
    UCSR0C = 0;

    switch (DataBits)
    {
        case 5: break;
        case 6: UCSR0C |= (1 << UCSZ00); break;
        case 7: UCSR0C |= (1 << UCSZ01); break;
        case 8: UCSR0C |= (1 << UCSZ01) | (1 << UCSZ00); break;
    }

    if (RX_Interrupt != 0)
        UCSR0B |= (1 << RXCIE0);
}

unsigned char CharReady() // returnerer 1 hvis en karakter er klar til at blive læst 
{
    return (UCSR0A & (1 << RXC0));
}

char ReadChar() // 
{
    while (!CharReady()); // vent til en karakter er klar
    return UDR0; // retuner tegnet
}

void SendChar(char c)
{
    while (!(UCSR0A & (1 << UDRE0))); //vent til registeret er klar
    UDR0 = c; //skriv tegnet til UDR0 registeret
}

void SendString(const char* str)
{
    while (*str != 0) //så længe vi ikke er ved 0
    {
        SendChar(*str); //send tegnet
        str++; //gå til næste tegn
    }
}

/*
Converts the integer "Tal" to an ASCII string - and then sends this string
using the USART.
*/


void SendInteger(int value)
{
    char buffer[7]; // Plads til +-32768 + 0
    itoa(value, buffer, 10); //int til ASCII konvertering
    SendString(buffer); //send strengen
}
