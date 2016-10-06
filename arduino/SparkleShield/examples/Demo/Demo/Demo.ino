#include <FastLED.h>
#include <SparkleShield.h>

SparkleShield sparkle;

void setup(){}

void loop() {
  sparkle.clear();

  // Set the pixel (x=0, y=0) to red rgb(255, 0, 0)
  sparkle.set(0, 0, CRGB(255, 0, 0));


  sparkle.show();  
  delay(10);
}
