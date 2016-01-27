# Sparkle Shield

The Sparkle Shield is an add-on shield for Arduino that has 70 individually
programmable full color LEDs arranged in a 7x10 matrix. It comes as an
unassembled kit that you can solder yourself with a few basic tools.

The Sparkle Shield comes with a bunch of cool animations, but it's also easy to
program your own using the free Arduino development kit (compatible with
PC/Mac/Linux) and the Sparkle Shield Arduino library.

For more information and assembly and programming instructions, go to
http://sparkleshield.com.


## Getting Started

[See the instructions](http://sparkleshield.com/pages/instructions) for setting up the library.



## Library

To include the library in your arduino project you should add it as usual, with FastLED also as dependency and then initialize it:

```cpp
// The required libraries
#include <FastLED.h>
#include <SparkleShield.h>

// Initialize the SparkleShield library
SparkleShield sparkle;

// Nothing required here, so it can be empty
void setup(){}

void loop(){
  // Your code
}
```



### .clear()

Deletes the previous screen. Recommended to call it at the beginning of your loop:

```cpp
void loop(){
  sparkle.clear();
  
  // Your code
}
```


### .set(x, y, color)

Sets the color for an individual pixel with the coordinates and two different types of colors. The X is the longer axis (10 LEDs) while the Y is the shorter one (7LEDs). Examples:

```cpp
sparkle.set(0, 0, CRGB(255, 0, 0));
```

Shen looking at the shield from the top with legible text, the 0, 0 is the top-right corner.


### .show()

Pushes the pixels into the LEDs so they are displayed. Recommended to use it at the end of your loop:


```cpp
void loop(){
  
  // Your code
  
  sparkle.show();
}
```





## Working with pixels

While there are many ways of using Sparkle Shield, here we'll show how to control individual pixels so you can work out your own logic. [This program](https://github.com/scottyallen/SparkleShield/blob/master/arduino/SparkleShield/examples/Demo/Demo.ino) shows a red pixel in the position `(x,y)=(0, 0)`:

```cpp
#include <FastLED.h>
#include <SparkleShield.h>

SparkleShield sparkle;
void setup(){}

// Do it once and once again
void loop() {
  sparkle.clear();
  
  // Set the pixel (x,y)=(0, 0) to red rgb(255, 0, 0)
  sparkle.set(0, 0, CRGB(255, 0, 0));
  
  sparkle.show();
  delay(10);
}
```

For the `loop()`, we first need to clear the previous code, execute the wanted logic and then show it on the screen. The `delay()` is not required for static images, but it is for animations.

We recommend separating the initialization logic from the actual pixel manipulation like this, so your code stays separated and clean:

```c++
void loop() {
  sparkle.clear();
  
  // Your code
  draw();
  
  sparkle.show();  
  delay(10);
}

void draw() {
  sparkle.set(0, 0, CRGB(255, 0, 0));
}
```

Now that you know how to manipulate individual pixels you can do many things with this method.
