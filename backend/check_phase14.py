import sys
from .check_phase10 import BASE, client, require
from .access import password

def verify(live=False):
    with client(live) as c:
        require(c.get("/api/overview").status_code == 401, "Check overview access")
        require(c.get("/login").status_code == 200, "Login page unavailable")
        result = c.post("/login", headers={"Origin": BASE}, data={
            "username": "analyst", "password": password()
        }, follow_redirects=False)
        require(result.status_code == 303, "Sign-in failed")
        try:
            require("TraceX" in c.get("/").text, "Dashboard missing")
            for hours in (1, 6, 24, 168):
                data = c.get(f"/api/overview?hours={hours}").raise_for_status().json()
                require(sum(data["trend"]["counts"]) <= data["events"], "Invalid event counts")
        finally:
            c.post("/logout", headers={"Origin": BASE}, follow_redirects=False)
        require(c.get("/api/overview").status_code == 401, "Sign-out failed")
        print("Verified sign-in, four chart ranges and sign-out.")

if __name__ == "__main__":
    verify("--live" in sys.argv)
