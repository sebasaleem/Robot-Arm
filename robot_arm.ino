/*
  Robot Arm - Arduino side
  Potentiometers: RV3(A0), RV2(A1), RV4(A3), RV1(A4)
  Servos: M1(D3), M2(D5), M3(D6), M4(D9)
  Sends "base,shoulder,elbow,gripper\\n" at 9600 baud
*/
#include <Servo.h>

const int NUM_JOINTS = 4;
const int potPins[NUM_JOINTS]   = {A1, A2, A3, A4};
const int servoPins[NUM_JOINTS] = {3, 5, 6, 9};

Servo servos[NUM_JOINTS];
int angles[NUM_JOINTS];
int lastAngles[NUM_JOINTS] = {-1, -1, -1, -1};

void setup() {
  Serial.begin(9600);
  for (int i = 0; i < NUM_JOINTS; i++) {
    servos[i].attach(servoPins[i]);
  }
}

void loop() {
  bool changed = false;

  for (int i = 0; i < NUM_JOINTS; i++) {
    int raw = analogRead(potPins[i]);          // 0..1023
    angles[i] = map(raw, 0, 1023, 0, 180);     // 0..180 degrees
    servos[i].write(angles[i]);

    if (abs(angles[i] - lastAngles[i]) >= 1) changed = true;
  }
  // Send only when something changed (reduces serial traffic)
  if (changed) {
    for (int i = 0; i < NUM_JOINTS; i++) {
      Serial.print(angles[i]);
      if (i < NUM_JOINTS - 1) Serial.print(',');
      lastAngles[i] = angles[i];
    }
    Serial.println();
  }
  delay(30);   // ~30 updates per second
}
