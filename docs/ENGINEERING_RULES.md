# PIL engineering rules

1. Conventional engineering is the default foundation.
2. AI is optional. Core functions must continue when every AI component is disabled.
3. Offline operation and no-AI operation are separate requirements and must be tested separately.
4. Prefer local processing and local communication when practical.
5. Essential actions must use explicit, testable rules.
6. Keep components modular and independently replaceable.
7. Test real hardware before claiming hardware support.
8. Record permissions, platform restrictions, and known limitations.
9. Do not collect, transmit, or retain data that an experiment does not need.
10. Do not access another person's devices, cameras, microphones, or network without authorization.
11. Do not expose experimental local services to the public internet.
12. Every experiment must document how to run it, how to stop it, and what has not been tested.
