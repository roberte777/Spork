# Backups and Restores

Spork provides an integrated mechanic for doing full installation backups of the database.

Open the Backups page from the admin area, or add `/admin/backups` to your instance URL.

From this page, you will be able to:

- See a list of available backups
- Create a backup
- Upload a backup
- Delete a backup (Confirmation Required)
- Download a backup
- Perform a restore

!!! tip
    If you're using Spork with SQLite all your data is stored in the /app/data/ folder in the container. You can easily perform entire site backups by stopping the container, and backing up this folder with your chosen tool. This is the **best** way to backup your data.

## Restoring from a Backup

To restore from a backup, first upload it to your instance from the Backups page. Once uploaded, it appears in the list of backups. You can also restore one of the backups already in the list.

Before importing it's critical that you understand the following:

- This is a destructive action and will delete all data in the database
- This action cannot be undone
- If this action is successful you will be logged out and you will need to log back in to complete the restore.

!!! tip
    If you are unable to log in after restoring and no "Invalid credentials" error is shown, restart the Spork container and try again.

!!! tip
    If for some reason the restore does not succeed, you can review the logs of what the issue may be, download the backup .ZIP and edit the contents of database.json to potentially resolve the issue. For example, if you receive an error restoring 'shopping-list' you can edit out the contents of that list while allowing other sections to restore. If you need help, [open an issue on GitHub](https://github.com/roberte777/Spork/issues).

!!! warning
    A backup can be restored into an instance running the same or a newer version of Spork. Restoring a backup made by a newer version is not supported.

### Postgres Note

Restoring the Database when using Postgres requires Spork to be configured with a postgres **superuser** account. This is due to our usage of massive deleting of data in the database and temporarily setting roles to perform the restore. To perform a restoration on Postgres you will need to _temporarily_ set the Spork user to a superuser account.

```sql
ALTER USER spork WITH SUPERUSER;

-- Run restore from Spork

ALTER USER spork WITH NOSUPERUSER;
```
