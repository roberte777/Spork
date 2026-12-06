# Installation Checklist

To install Spork on your server, there are a few steps for proper configuration. Let's go through them.

!!! tip TLDR

    Don't need step-by-step? Check out:

    - [SQLite docker-compose](./sqlite.md)
    - [Postgres docker-compose](./postgres.md)

## Pre-work

To deploy spork on your local network, it is highly recommended to use Docker to deploy the image straight from the GitHub registry. Using the docker-compose templates provided, you should be able to get a stack up and running easily by changing a few default values and deploying. You can deploy with either SQLite (default) or Postgres. SQLite is sufficient for most use cases. Additionally, with Spork's automated backup and restore functionality, you can easily move between SQLite and Postgres as you wish.

[Get Docker](https://docs.docker.com/get-docker/)

[Get Docker Compose](https://docs.docker.com/compose/install/)

[Spork on GitHub registry](https://github.com/roberte777/Spork/pkgs/container/spork)

- linux/amd64
- linux/arm64

!!! warning "32bit Support"

    Due to a build dependency limitation, Spork is not supported on 32bit ARM systems. If you're running into this limitation on a newer Raspberry Pi, please consider upgrading to a 64bit operating system on the Raspberry Pi.

## Step 1: Deployment Type

SQLite is a popular, open source, self-contained, zero-configuration database that is the ideal choice for Spork when you have 1-20 Users and your concurrent write operations will be some-what limited.

PostgreSQL might be considered if you need to support many concurrent users. In addition, some features are only enabled on PostgreSQL, such as fuzzy search.

You can find the relevant ready to use docker-compose files for supported installations at the links below.

- [SQLite](./sqlite.md)
- [PostgreSQL](./postgres.md)

## Step 2: Setting up your files.

The following steps work on most Linux distributions. They are not required; they are one way to organize services on a server.

1. SSH into your server and navigate to the home directory of the user you want to run Spork as. If that is your current user, you can use `cd ~` to ensure you're in the right directory.
2. Create a directory called `docker` and navigate into it: `mkdir docker && cd docker` (this is optional, if you organize your docker installs separate from everything else)
3. Do the same for spork: `mkdir spork && cd spork`
4. Create a docker-compose.yaml file in the spork directory: `touch docker-compose.yaml`
5. Use the text editor of your choice to edit the file and copy the contents of the docker-compose template for the deployment type you want to use: `nano docker-compose.yaml` or `vi docker-compose.yaml`

## Step 3: Customizing The `docker-compose.yaml` files.

After you've decided how to set up your files, it's important to set a few ENV variables to ensure that you can use all the features of Spork. Verify that:

- [x] You've configured the relevant ENV variables for your database selection in the `docker-compose.yaml` files.
- [x] You've configured the [SMTP server settings](./backend-config.md#email) (used for invitations, password resets, etc). You can setup a [google app password](https://support.google.com/accounts/answer/185833?hl=en) if you want to send email via gmail.
- [x] You've set the [`BASE_URL`](./backend-config.md#general) variable.
- [x] You've set the `DEFAULT_EMAIL`, `DEFAULT_GROUP`, and `DEFAULT_HOUSEHOLD` variables.

## Step 4: Startup

After you've configured your database and updated the `docker-compose.yaml` files, you can start Spork by running the following command in the directory where you've added your `docker-compose.yaml`.

```bash
$ docker compose up -d
```

You should see the container start up without error. You should now be able to access Spork at [http://localhost:9925](http://localhost:9925).

!!! tip "Default Credentials"

    **Username:** changeme@example.com

    **Password:** MyPassword

## Step 5: Validate Installation

After the startup is complete, you should see a login screen. Use the default credentials above to log in and navigate to `/admin/site-settings`. Here, you'll find a summary of your configuration details and their respective status. Before proceeding, you should validate that the configuration is correct. For any warnings or errors the page will display an error and notify you of what you need to verify.

## Step 6: Backup

Spork provides a full site data backup mechanism through the UI, but it does not make backups for you.

These backups are just plain .zip files that you can download from the UI or access via the mounted volume on your system. For complete data protection you MUST store these backups somewhere safe, outside of the server where they are deployed.

## Appendix

### Docker Tags

See all available tags on [GitHub](https://github.com/roberte777/Spork/pkgs/container/spork).

`ghcr.io/roberte777/spork:nightly`

The nightly build is built from every commit to the `main` branch and may contain bugs. Use it to help catch bugs before they reach a release, or if you like living on the edge.

`ghcr.io/roberte777/spork:<version>`

We also provide versioned containers that allow to pin to a specific release. Each time a new release is built a new tag will be pushed with the version. These are great to pin to a specific version and allows you to have absolute control on when you upgrade your container.

`ghcr.io/roberte777/spork:latest`

The latest tag provides the latest released image of Spork.
