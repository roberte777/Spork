# Building Packages

Each pull request merged into `main` cuts a release: a patch bump by default, or a minor bump with the `minor version` label. The `no release` label skips it. The release builds the Docker image and pushes it to `ghcr.io/roberte777/spork`. Every push to `main` also publishes the `nightly` tag.

## Python packages

To build Python packages locally for testing, use the [dev shell](starting-dev-server.md#prerequisites) and run `just py-package`. It builds the frontend, copies it into the Python package, and builds the package into `dist/`.

It also writes two requirements files. `dist/dependencies.txt` pins the dependencies alone, and `dist/requirements.txt` adds the package that was just built. The Docker image installs from both, so that a change to spork's own code does not rebuild the dependencies.

The Python package can be installed with all of its dependencies pinned to the versions tested by the developers with:
```sh
pip3 install -r dist/requirements.txt --find-links dist
```

To install with the latest but still compatible dependency versions, instead run `pip3 install dist/spork-$VERSION-py3-none-any.whl` (where `$VERSION` is the version of spork to install).

## Docker image
One way to build the Docker image is to run the following command in the project root directory:
```sh
docker build --tag spork:dev --file docker/Dockerfile --build-arg COMMIT=$(git rev-parse HEAD) .
```

The Docker image can be built from the pre-built Python packages with `just docker-build`. This is equivalent to:
```sh
docker build --tag spork:dev --file docker/Dockerfile --build-arg COMMIT=$(git rev-parse HEAD) --build-context packages=dist .
```
