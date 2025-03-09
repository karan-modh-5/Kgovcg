import argparse
import sys
import re
import ipaddress
import os
import math
import time

version = "1.0.0" # Version of the script

# Variables for storing input parameters
server_ip = ""
server_port = ""

# Function to validate if the input is a valid IP address
def is_valid_ip(ip):
    ip_pattern = re.compile(r"^(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\."
                            r"(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\."
                            r"(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\."
                            r"(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$") # Regular expression for IPv4
    return bool(ip_pattern.match(ip))  # Return True if valid, False otherwise    

# Function to validate subnet mask input
def is_valid_subnet_mask(subnet_mask):
    try:
        subnet = ipaddress.IPv4Network(f"0.0.0.0/{subnet_mask}", strict=False)  # Parse subnet mask
        return not subnet.with_prefixlen.endswith('/0')  # Ensure the subnet is valid
    except ValueError:
        return False

# Function to check if input is valid port
def is_valid_port(input_str):
    input_numeric = re.match(r"^\d{2,}$", input_str) is not None
    try:
        if int(input_str) < 65535:
            return True
        else:
            return False
    except:
        return False

# Argument parser setup for command-line inputs
parser = argparse.ArgumentParser(description="Grandstream Open VPN configuration file generator")
parser.add_argument("-v", action="store_true", help="Print version info")
parser.add_argument("-i", help="OpenVPN IP Address")
parser.add_argument("-p", type=str, default="1194", help="OpenVPN Port number")

# Parse the command-line arguments
args = parser.parse_args()
# Handle version argument
if args.v:
    print("\nkgovcg version: {}".format(version))
    sys.exit(0)

if args.i:
    if is_valid_ip(args.i):
        server_ip = args.i

if args.p:
    if is_valid_port(args.p):
        server_port = args.p

# Function to get the configuration file paths
def get_config_file(project, vpn_type_index):
    global ca_cert, client_cert, client_key, kgovcg, script_directory, folder_path
    kgovcg = "kgovcg"
    script_directory = os.getcwd()  # Get the current script directory
    folder_path = os.path.join(script_directory, kgovcg, project)  # Set folder path based on project name
    
    # Create the directory if it doesn't exist
    if not os.path.exists(folder_path):
        os.makedirs(folder_path)
        print(f"Folder '{folder_path}' created successfully.")
    else:
        print(f"Folder '{folder_path}' already exists.")

    ca_cert_file = input("Enter CA Cert file name here:") or  "ca.crt"
    try:
        if ca_cert_file.split('.')[-1] == "crt":
            with open(ca_cert_file, mode='r', newline='') as ca_cert_load:
                extract_ca_cert = ca_cert_load.read().split('-----BEGIN CERTIFICATE-----')[1].split('-----END CERTIFICATE-----')
                ca_cert = "-----BEGIN CERTIFICATE-----" + extract_ca_cert[0] + "-----END CERTIFICATE-----"
        else:
            print("[Error] Can not find CA certificate File")
    except:
        print("[Error] Selected ca certificate file is invalid.")
    if vpn_type_index in (1, 3):
        client_cert_file = input("Enter client Cert file name here:") or "client.crt"
        client_key_file = input("Enter client key file name here:") or "client.key"
        try:
            if client_cert_file.split('.')[-1] == "crt":
                with open(client_cert_file, mode='r', newline='') as client_cert_load:
                    extract_client_cert = client_cert_load.read().split('-----BEGIN CERTIFICATE-----')[1].split('-----END CERTIFICATE-----')
                    client_cert = "-----BEGIN CERTIFICATE-----" + extract_client_cert[0] + "-----END CERTIFICATE-----"
            else:
                print("[Error] Selected client certificate file is invalid.")
            if client_key_file.split('.')[-1] == "key":
                with open(client_key_file, mode='r', newline='') as client_key_load:
                    extract_client_key = client_key_load.read().split('-----BEGIN PRIVATE KEY-----')[1].split('-----END PRIVATE KEY-----')
                    client_key = "-----BEGIN PRIVATE KEY-----" + extract_client_key[0] + "-----END PRIVATE KEY-----"
            else:
                print("[Error] Selected client key file is invalid.")
        except:
            print("[Error] Can not find Client certificate or key")
        return ca_cert, client_cert, client_key
    return ca_cert

def generate_config_file(server_ip,server_port,vpn_type_index):

    config_part = f"""client
dev tun
proto udp
remote {server_ip} {server_port}
resolv-retry infinite
nobind
persist-key
persist-tun
remote-cert-tls server
comp-lzo
verb 3
cipher AES-256-CBC
data-ciphers-fallback AES-256-CBC
data-ciphers AES-256-CBC
auth SHA256
auth-nocache"""

    auth_part = f"""
auth-user-pass"""

    ca_cert_part = f"""
<ca>
{ca_cert}
</ca>"""

    if vpn_type_index in (1, 3):
        client_cert_key_part = f"""
<cert>
{client_cert}
</cert>
<key>
{client_key}
</key>"""

    if vpn_type_index == 1:
        return config_part + ca_cert_part + client_cert_key_part
    if vpn_type_index == 2:
        return config_part + auth_part + ca_cert_part
    if vpn_type_index == 3:
        return config_part + auth_part + ca_cert_part + client_cert_key_part

def display_choice(types):
    for index, ip in types.items():
        print(f" {index}: {ip}")

def choose_type(types):
    while True:
        display_choice(types)
        try:
            choice = int(input("Choose OpenVPN type by entering the corresponding number: "))
            if 1 <= choice <= len(types):
                chosen_type = list(types.items())[choice - 1]
                return chosen_type
            else:
                print("Invalid number. Please enter a number corresponding to the listed types.")
        except ValueError:
            print("Invalid input. Please enter a number.")

def main(server_ip, server_port):
    site_name = input("Enter Site Name > ")
    if server_ip == "":
        while True:
            server_ip = input("Enter OpenVPN Server IP Address > ")
            if is_valid_ip(server_ip):
                if is_valid_subnet_mask(server_ip):
                    print("Entered value is Subnet Mask not IP Addresss")
                    continue
                else:
                    break
            else:
                print("Invalid IP address. Please enter a valid IPv4 address.")
    if server_port == "":
        while True:
            server_port = input("Enter OpenVPN Port: (default:1194) ") or "1194"
            if is_valid_port(server_port):
                server_port = int(server_port)
                break

    types = {1:"SSL VPN", 2:"User Authentication VPN", 3:"SSL + User Authentication"}
    vpn_type_index, vpn_type = choose_type(types)
    print(vpn_type_index, vpn_type)
    get_config_file(site_name, vpn_type_index)
    config_file_content = generate_config_file(server_ip,server_port,vpn_type_index)
    print(config_file_content)
    openvpn_config_file_path = folder_path + "\\" + site_name + "-" + "kgovcg.ovpn"
    try:
        with open(openvpn_config_file_path, 'w') as file:
            file.write(config_file_content)
        print(f"File '{openvpn_config_file_path}' created and content saved successfully!")
    except Exception as e:
        print(f"An error occurred: {e}")

try:
    if __name__ == "__main__":
        main(server_ip, server_port)
except:
    print("\nkgovcg Stop Executing.")

finally:
    print("\n[kgovcg_v{}]:".format(version))
