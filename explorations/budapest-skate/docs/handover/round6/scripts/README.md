# Small helpers of round 6

They were written for one container; the paths in them (`/tmp/claude-0/s/116568036333/scratchpad/...`, `/home/user/budapest-*`) have to be changed in another one. None of them belongs to the game.

| script | what it does |
|---|---|
| `lead_copy.sh` | brings the data of the river and ground team into the common build, once, before `ground.py` |
| `own_build <name>` | a private copy of the packed city that costs no room (overlay file system); after a restart of the container it has to be mounted again |
| `own_models` | the same for the landmark models in a worktree |
| `unit.sh`, `pytests.sh` | all quick unit tests, all Python tests, one log for each file, in parts that run at the same time |
| `steps.py` | writes the list of steps of `pack_all.sh` in the agreed order with fresh numbers, when branches that add steps were merged |
| `addr.py`, `near_photos.py`, `front_cam.py` | find a house by its address, photographs near it, and the camera for a picture of its front |
| `known/` | for models after photographs: camera from known points (`cam.py`), several photographs together (`joint.py`), triangles by function (`count.py`), overlap with neighbours (`overlap.py`), heights and roofs from the aerial data (`heights.py`, `roofs.py`), export and test (`close.sh`), pictures in the renderer of the game (`studio.sh`), loading a photograph from Wikimedia Commons (`get.py`), the record of a building in the data (`look.py`) |
