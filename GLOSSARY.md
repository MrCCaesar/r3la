# R3LA locomotion

These terms describe how a velocity-tracking policy responds to left-right reflection.

## Language

**Left-right reflection**:
A change of coordinates that exchanges the robot's left and right sides and reverses lateral velocity and yaw rate. Applying the same reflection twice restores the original observation or action.

**Mirror-equivariant policy**:
A policy whose action distribution under a **left-right reflection** matches the reflected distribution of the original actions.

**Mirror-invariant value**:
A value estimate that stays the same under **left-right reflection**. For an action value, the observation and the action are reflected together.

**Symmetry augmentation**:
Training on additional examples obtained by reflecting observations and actions. A policy trained with these examples may still violate the defining property of a **mirror-equivariant policy**.

**M20 action**:
A command for twelve leg joint positions and four wheel speeds. Under **left-right reflection**, corresponding legs and wheels exchange sides and hip abduction commands reverse sign.

**Terrain height scan**:
A vector of terrain height samples at ordered locations around the robot. Under **left-right reflection**, each sample exchanges places with the sample at the corresponding reflected location.
