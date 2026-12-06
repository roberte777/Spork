# Updating Spork

!!! warning "Read The Release Notes"
    Read the release notes before you upgrade your container, and back up your data first. Spork migrates its database automatically on startup, but a backup lets you roll back if something goes wrong.

    ### Before Upgrading
     - [Read The Release Notes](https://github.com/roberte777/Spork/releases)
     - Identify Breaking Changes
     - Create a Backup and Download from the UI
     - Upgrade

## Backing Up Your Data

[See Backups and Restore Section](../getting-started/usage/backups-and-restoring.md) for details on backing up your data

## Docker
For all setups using Docker, the updating process looks something like this:

- Stop the container using `docker compose down`
- If you are not using the latest tag, change the version (image tag) in your docker-compose file
- Pull the latest image using `docker compose pull`
- Start the container again using `docker compose up -d`

## Reprocessing Recipe Images

Spork includes a script that reprocesses existing recipe images. It can shrink images on disk and produce sharper thumbnails for recipes whose images were processed by an older algorithm.

```shell
docker exec -it spork bash
python /opt/spork/lib64/python3.14/site-packages/spork/scripts/reprocess_images.py
```

### Options
 - `--workers N`: Number of worker threads (default: 2, safe for low-powered devices)
 - `--force-all`: Reprocess all recipes regardless of current image state
