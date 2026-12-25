droplet_name = "masing-demo"
region       = "sgp1"
droplet_size = "s-1vcpu-2gb"

do_ssh_keys = ["9c:15:66:1f:ee:45:ce:75:fd:fe:1e:87:f4:fd:55:b7"] # Kenneth@MacbookPro

kenneth_ssh_keys = [
  "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOoXCFrKtvMYYNKkwKQfZbCC3kcpYitUo0zgT0IJ/v7B kennmasing@KENNETHs-MacBook-Pro.local",
]

hermes_ssh_keys = [
  "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIONx3BiyodRoZM6HKbjVL1P+VCD6TOF3swgD38tQaAMr hermes@kennmasing-mac zuitt-demo",
  "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIAjywVC8RqTMzyHgfbRt3BYQCFR9UA+KJ3vytpuw5Z3F masings@agentic-loop hermes-cloud", # deploy key: Terraform on agentic-loop
]

deploy_host = "masing-demo"

# GHCR tags built by each app repo's "Publish image" workflow (sha-<7-char commit>)
image_tags = {
  "kisetsuspa-web"           = "sha-1b80f74"
  "airline-booking-system"   = "1.1.2"
  "masings-calculator"       = "sha-85eb9ed"
  "auth-app-server"          = "sha-fde72b7"
  "auth-app-client"          = "sha-fde72b7"
  "kisetsu-scheduler-server" = "sha-ff33685"
  "kisetsu-scheduler-client" = "sha-0ee9584"
  "b40-capstone1-revamp"     = "sha-868911d"
  "hollow-hall-server"       = "1.3.0" # release-built semver tags
  "hollow-hall-client"       = "1.0.1"
  # Release-built tags verified through anonymous GHCR manifest reads.
  # Follow existing release naming: git vX.Y.Z -> GHCR X.Y.Z (no v).
  "pika-cha-server" = "1.0.1"
  "pika-cha"        = "1.4.0"
  # Linea EHR staging (staging-linea-ehr.masings.com); repo tags vX.Y.Z -> GHCR X.Y.Z
  "ehr-server" = "1.0.1"
  "ehr-client" = "1.0.0"
}

# One conf.d/<key>.conf each, from files/site.conf.tftpl. Sites needing custom routing:
# put a hand-written file in proxy/conf.d/ instead.
simple_sites = {
  kisetsuspa = {
    host     = "kisetsuspa.masings.com"
    upstream = "kisetsuspa:80"
  }
  airline-booking-system = {
    host     = "airline-booking-system.masings.com"
    upstream = "airline-booking-system:80"
  }
  altmobility = {
    host     = "altmobility.masings.com"
    upstream = "altmobility:80"
  }
}

# Apps removed from apps/: the deploy stops their containers and deletes /srv/apps/<name>.
# portfolio.masings.com now redirects to kenneth.masings.com (proxy/conf.d/portfolio-redirect.conf).
retired_apps = ["portfolio"]

cert_name     = "masings-apps"
certbot_email = "kennethmasing@gmail.com"
