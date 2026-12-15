
#include <stdint.h>

/* =====================================================
   STM32F411 REGISTER DEFINITIONS
   Clock assumed: HSI = 16 MHz
   ===================================================== */

/* RCC */
#define RCC_AHB1ENR   (*(volatile uint32_t*)0x40023830)
#define RCC_APB1ENR   (*(volatile uint32_t*)0x40023840)
#define RCC_APB2ENR   (*(volatile uint32_t*)0x40023844)

/* GPIOA */
#define GPIOA_MODER   (*(volatile uint32_t*)0x40020000)
#define GPIOA_AFRL    (*(volatile uint32_t*)0x40020020)

/* ADC1 */
#define ADC1_SR       (*(volatile uint32_t*)0x40012000)
#define ADC1_CR1      (*(volatile uint32_t*)0x40012004)
#define ADC1_CR2      (*(volatile uint32_t*)0x40012008)
#define ADC1_SMPR2    (*(volatile uint32_t*)0x40012010)
#define ADC1_SQR1     (*(volatile uint32_t*)0x4001202C)
#define ADC1_SQR3     (*(volatile uint32_t*)0x40012034)
#define ADC1_DR       (*(volatile uint32_t*)0x4001204C)

/* USART2 */
#define USART2_SR     (*(volatile uint32_t*)0x40004400)
#define USART2_DR     (*(volatile uint32_t*)0x40004404)
#define USART2_BRR    (*(volatile uint32_t*)0x40004408)
#define USART2_CR1    (*(volatile uint32_t*)0x4000440C)
#define USART2_CR2    (*(volatile uint32_t*)0x40004410)
#define USART2_CR3    (*(volatile uint32_t*)0x40004414)

/* TIM2 */
#define TIM2_CR1      (*(volatile uint32_t*)0x40000000)
#define TIM2_DIER     (*(volatile uint32_t*)0x4000000C)
#define TIM2_SR       (*(volatile uint32_t*)0x40000010)
#define TIM2_EGR      (*(volatile uint32_t*)0x40000014)
#define TIM2_PSC      (*(volatile uint32_t*)0x40000028)
#define TIM2_ARR      (*(volatile uint32_t*)0x4000002C)

/* NVIC */
#define NVIC_ISER0    (*(volatile uint32_t*)0xE000E100)

/* =====================================================
   CONFIGURATION
   ===================================================== */

#define BUFFER_SIZE 256

#define SAMPLE_RATE 1000U

/* Circular buffer */
volatile uint16_t sample_buffer[BUFFER_SIZE];

volatile uint16_t buffer_head = 0;
volatile uint16_t buffer_tail = 0;

volatile uint32_t dropped_samples = 0;

/* =====================================================
   GPIO INITIALIZATION
   ===================================================== */

void GPIO_Init(void)
{
    /* Enable GPIOA clock */
    RCC_AHB1ENR |= (1U << 0);

    /* PA0 = Analog mode for ADC1_IN0 */
    GPIOA_MODER &= ~(3U << 0);
    GPIOA_MODER |=  (3U << 0);

    /* PA2 = Alternate function mode */
    GPIOA_MODER &= ~(3U << 4);
    GPIOA_MODER |=  (2U << 4);

    /* PA2 = AF7 (USART2_TX) */
    GPIOA_AFRL &= ~(0xFU << 8);
    GPIOA_AFRL |=  (7U << 8);
}

/* =====================================================
   ADC INITIALIZATION
   ===================================================== */

void ADC_Init(void)
{
    /* Enable ADC1 clock */
    RCC_APB2ENR |= (1U << 8);

    /* ADC disabled during configuration */
    ADC1_CR2 = 0;

    /* 12-bit resolution */
    ADC1_CR1 = 0;

    /* ADC channel 0 sampling time = 480 cycles */
    ADC1_SMPR2 &= ~(7U << 0);
    ADC1_SMPR2 |=  (7U << 0);

    /* One conversion in regular sequence */
    ADC1_SQR1 = 0;

    /* First conversion = channel 0 (PA0) */
    ADC1_SQR3 = 0;

    /* Enable ADC */
    ADC1_CR2 |= (1U << 0);
}

/* =====================================================
   ADC READ FUNCTION
   ===================================================== */

uint16_t ADC_Read(void)
{
    /* Start software conversion */
    ADC1_CR2 |= (1U << 30);

    /* Wait for conversion complete */
    while (!(ADC1_SR & (1U << 1)))
    {
    }

    /* Read 12-bit ADC result */
    return (uint16_t)(ADC1_DR & 0x0FFFU);
}

/* =====================================================
   USART2 INITIALIZATION+
   ===================================================== */

void USART2_Init(void)
{
    /* Enable USART2 clock */
    RCC_APB1ENR |= (1U << 17);

    /* Disable USART before configuration */
    USART2_CR1 = 0;
    USART2_CR2 = 0;
    USART2_CR3 = 0;

    /*
       PCLK1 = 16 MHz
       Baud rate = 115200
       USARTDIV = 16 MHz / 115200
       BRR = 139 (approximately)
    */
    USART2_BRR = 139;

    /* Enable transmitter and USART */
    USART2_CR1 = (1U << 3) | (1U << 13);
}

/* =====================================================
   USART2 TRANSMIT CHARACTER
   ===================================================== */

void USART2_SendChar(char data)
{
    /* Wait until transmit data register is empty */
    while (!(USART2_SR & (1U << 7)))
    {
    }

    USART2_DR = (uint8_t)data;
}

/* =====================================================
   USART2 SEND STRING
   ===================================================== */

void USART2_SendString(const char *str)
{
    while (*str)
    {
        USART2_SendChar(*str++);
    }
}

/* =====================================================
   SEND ADC SAMPLE AS FOUR ASCII DIGITS
   Example: 0256
   ===================================================== */

void USART2_SendSample(uint16_t value)
{
    if (value > 4095U)
    {
        value = 4095U;
    }

    USART2_SendChar('0' + (value / 1000U));
    USART2_SendChar('0' + ((value / 100U) % 10U));
    USART2_SendChar('0' + ((value / 10U) % 10U));
    USART2_SendChar('0' + (value % 10U));

    USART2_SendChar('\r');
    USART2_SendChar('\n');
}

/* =====================================================
   TIM2 INITIALIZATION
   16 MHz timer clock
   PSC = 15 gives 1 MHz timer counter
   ARR = 999 gives 1000 Hz update frequency
   ===================================================== */

void TIM2_Init(void)
{
    /* Enable TIM2 clock */
    RCC_APB1ENR |= (1U << 0);

    /* Stop timer during configuration */
    TIM2_CR1 = 0;

    /* Prescaler */
    TIM2_PSC = 15;

    /* Auto reload */
    TIM2_ARR = 999;

    /* Generate update event */
    TIM2_EGR = 1;

    /* Clear timer status flags */
    TIM2_SR = 0;

    /* Enable update interrupt */
    TIM2_DIER |= (1U << 0);

    /* Enable TIM2 interrupt in NVIC (IRQ 28) */
    NVIC_ISER0 = (1U << 28);

    /* Start timer */
    TIM2_CR1 |= (1U << 0);
}

/* =====================================================
   TIM2 INTERRUPT SERVICE ROUTINE
   Runs once per timer update.
   Reads ADC and stores the sample in circular buffer.
   ===================================================== */

void TIM2_IRQHandler(void)
{
    if (TIM2_SR & (1U << 0))
    {
        /* Clear update interrupt flag */
        TIM2_SR &= ~(1U << 0);

        /* Read ADC sample */
        uint16_t value = ADC_Read();

        /* Calculate next buffer position */
        uint16_t next = (buffer_head + 1U) % BUFFER_SIZE;

        /* Check whether buffer is full */
        if (next != buffer_tail)
        {
            sample_buffer[buffer_head] = value;

            /* Memory barrier before publishing new head */
            __asm volatile ("dmb" ::: "memory");

            buffer_head = next;
        }
        else
        {
            dropped_samples++;
        }
    }
}

/* =====================================================
   MAIN FUNCTION
   ===================================================== */

int main(void)
{
    GPIO_Init();

    ADC_Init();

    USART2_Init();

    TIM2_Init();

    /* Enable global interrupts */
    __asm volatile ("cpsie i");

    while (1)
    {
        /* Check whether buffer contains a sample */
        if (buffer_tail != buffer_head)
        {
            /* Read sample from buffer */
            uint16_t value = sample_buffer[buffer_tail];

            /* Advance buffer tail */
            buffer_tail = (buffer_tail + 1U) % BUFFER_SIZE;

            /* Transmit sample to Python */
            USART2_SendSample(value);
        }
    }
}
