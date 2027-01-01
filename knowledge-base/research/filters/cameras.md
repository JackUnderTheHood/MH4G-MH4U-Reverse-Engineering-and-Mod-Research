# Reconstruct the camera before comparing stereo images

Start from the active camera slot and a single update. The [projection history](../display/projection.md) describes the original aspect and surface questions. Here the first test is whether the two views have the expected displacement before any transfer occurs.

## Check matrix direction

J12-10200 receives the destination, eye, up and target in R0 through R3. Normalize target minus eye to obtain forward. Normalize the cross product of forward and up to obtain right. The corrected up direction is right crossed with forward. The rows are right, corrected up and minus forward. Finish each row with minus its dot product with the eye.

J12-00469 inverts a three-by-four affine transform. The [probe](../../tools/frustum_probes.py) checks both multiplication orders with scale and shear, including a negative factor. It also supplies an exactly singular transform. The call returns zero and the destination retains its old contents. Always check success before interpreting the result. J12-10258 reads an inverse to recover the eye and basis. J12-10254 stores the eye at work area +0x18 and directions at +0x24.

## Compare the two controlled views

Use horizontal bounds −1 and 1, vertical bounds −0.5 and 0.5, near 1, far 100, and a scale limit of 100. Call J12-10255 with a nonnegative strength. In J12-10256 put distance and weight in VFP s0 and s1. With the input enabled and distance below 100 the checked displacement is

~~~text
shift = distance * strength * weight * slider / (2 * (100 - distance))
~~~

Strength seven, distance ten, weight one and slider one give a shift of about 0.389. One eye gains the shift in the view translation and gains `shift / distance` in the frustum. The other loses the corresponding values. Distance reaching or exceeding the limit, an inhibited sample, zero strength or a zero slider gives no shift here. The 576 comparisons vary the eye, weight and inputs. Keep the supplied limit and frustum in the test description. Neither is a universal camera constant.

J12-10201 constructs the projection from explicit bounds. J12-10199 can rotate the first two rows in quarter turns. Check matrix convention and screen rotation before comparing the first two rows with another capture. A positive live sample for this computation and [the previously applied bit](../screens/settings.md) are separate inputs.
