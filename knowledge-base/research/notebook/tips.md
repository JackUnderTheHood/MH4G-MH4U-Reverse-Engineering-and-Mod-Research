# Separate registration from the tips directory

The [previous observation](../display/menus.md) used `0x00D31EAC` in the Japanese build. The index groups this location with code that begins 448 bytes earlier. The two calls have different results.

| Starting point | JPN 1.2 | USA 1.1 | EUR 1.1 | Result |
| --- | --- | --- | --- | --- |
| `J12-25135` | 0x00D31CEC | 0x00D50324 | 0x00D50374 | Register a software keyboard scene base with size 72 |
| Inside that interval at +0x1C0 | 0x00D31EAC | 0x00D504E4 | 0x00D50534 | Write the tips directory and initialize the notes workspace |

The first path returns through a cleanup service. The interior call has its own setup. The [probe](../../tools/notebook_probes.py) starts both paths with two fills and keeps the two interior tests out of the entry total.

The directory has 150 four-byte items, ending just before the shared guide workspace. Eleven items point to other rows. For each of the 139 articles read the **little-endian pair at +1**. Several starts exceed 255. Sorting the starts gives a way to construct test inputs. Display order would put several earlier offsets after later ones.

`J12-12160` requests a title in bank eleven at 36 plus the selection and a body in that bank at 186 plus the supplied article start and the current page. With the historical 270-body range the constructed requests hit each record from 186 through 455 once. The test checks arithmetic and the two destinations. It does not prove which page increments the controller permits for each article.

The [guide branch](../notes/reading.md) shares a current page with this path. At the outer selector `J12-12088`, opening wins when the direct word contains both open and close. Three selections call three different handlers. High bits in the secondary word do not open or close the menu.
