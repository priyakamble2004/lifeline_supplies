# Deploying LifeLine Supplies for free (Render + Aiven MySQL)

You need: a GitHub account, an Aiven account (database) and a Render account (website).
Neither Aiven nor Render asked for a card at sign-up when I checked, but free plans change,
so look at each site's pricing page on the day you deploy.

## Step 1. Put the project on GitHub
1. Create a new empty repository on github.com (for example `lifeline-supplies`). Do not tick "add README".
2. In the project folder (the one with manage.py) run:
```
git init
git add .
git commit -m "LifeLine Supplies"
git branch -M main
git remote add origin https://github.com/YOUR-NAME/lifeline-supplies.git
git push -u origin main
```

## Step 2. Create the database on Aiven
1. Sign up at aiven.io and create a new service. Choose **MySQL** and the **Free** plan, then create it.
2. Wait until it says Running, then open the service Overview page and note:
   Host, Port, User, Password, Database name.
3. Check that the service accepts connections from anywhere (Overview, "Allowed IP addresses").

## Step 3. Create the website on Render
1. Sign up at render.com with your GitHub account.
2. New + then Web Service, then pick your repository.
3. Fill in:
   - Language: Python 3
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `sh start.sh`
   - Instance Type: Free
4. Add these environment variables:

| Name | Value |
|---|---|
| SECRET_KEY | any long random text (30+ characters) |
| DEBUG | 0 |
| MYSQL_NAME | the Database name from Aiven (often defaultdb) |
| MYSQL_USER | the User from Aiven (often avnadmin) |
| MYSQL_PASSWORD | the Password from Aiven |
| MYSQL_HOST | the Host from Aiven |
| MYSQL_PORT | the Port from Aiven |
| SEED_DEMO | 1 (adds sample data on the first start; set it to 0 afterwards) |

5. Click Create Web Service and wait for the build to finish.
   Your site opens at https://your-name.onrender.com.

## Things to know
- A free Render site goes to sleep after about 15 minutes without visitors.
  The first visit afterwards takes 30 to 60 seconds. Open the site before your demo.
- Do not use SQLite on Render's free plan: its files are erased on restart.
  That is why the data lives in Aiven.
- Demo logins after SEED_DEMO=1: demo_manager, demo_centre1, demo_centre2, password Demo@12345.
- To update the site: change the code, then `git add .`, `git commit -m "update"`, `git push`.
  Render redeploys by itself.

## If something goes wrong
- Build fails with a Python version error: add the environment variable PYTHON_VERSION = 3.12.8 and redeploy.
- "Set the SECRET_KEY environment variable": you forgot SECRET_KEY.
- Login shows a CSRF error: make sure DEBUG is 0 and open the site with https.
- Database error: re-check the five MYSQL_ values, and make sure the Aiven service is Running.
- Open the Logs tab on Render and read the last red line. It nearly always names the problem.
