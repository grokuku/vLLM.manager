import configparser
from typing import List

# FIX: Changed relative import to absolute import
from schemas import ServerConfig

CONFIG_FILE = "servers.conf"

def load_servers_from_config() -> List[ServerConfig]:
    """
    Reads the servers.conf file and returns a list of ServerConfig objects.
    If the file does not exist, it returns an empty list.
    """
    config = configparser.ConfigParser()
    # The read operation is safe and won't fail if the file doesn't exist.
    config.read(CONFIG_FILE)
    
    servers = []
    for section in config.sections():
        if section.startswith("server_"):
            try:
                server_data = {
                    "model": config.get(section, "model"),
                    "port": config.getint(section, "port"),
                    "gpu_id": config.getint(section, "gpu_id"),
                    "gpu_memory_utilization": config.getfloat(section, "gpu_memory_utilization")
                }
                servers.append(ServerConfig(**server_data))
            except (configparser.NoOptionError, ValueError) as e:
                print(f"Warning: Could not load server from section '{section}'. Error: {e}")
    
    return servers

def save_servers_to_config(servers: List[ServerConfig]):
    """
    Writes the current list of server configurations to the servers.conf file.
    This will overwrite the existing file.
    """
    config = configparser.ConfigParser()
    
    for server in servers:
        section_name = f"server_{server.port}"
        config[section_name] = {
            "model": server.model,
            "port": str(server.port),
            "gpu_id": str(server.gpu_id),
            "gpu_memory_utilization": str(server.gpu_memory_utilization)
        }
        
    with open(CONFIG_FILE, 'w') as configfile:
        # FIX: Write a proper comment header instead of adding a malformed section.
        configfile.write("# This file stores the configuration of vLLM servers managed by vLLM.manager.\n")
        configfile.write("# It is automatically generated and will be overwritten.\n\n")
        config.write(configfile)