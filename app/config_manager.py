#### app/config_manager.py
import configparser
from typing import List

from schemas import ServerConfig

CONFIG_FILE = "servers.conf"

def load_servers_from_config() -> List[ServerConfig]:
    """
    Reads the servers.conf file and returns a list of ServerConfig objects.
    If the file does not exist, it returns an empty list.
    """
    config = configparser.ConfigParser()
    config.read(CONFIG_FILE)
    
    servers = []
    for section in config.sections():
        # MODIFICATION: On ne se base plus sur "server_", mais n'importe quelle section est une config.
        # L'ID est maintenant le nom de la section elle-même.
        try:
            server_data = {
                "id": section, # L'ID est le nom de la section.
                "model": config.get(section, "model"),
                "port": config.getint(section, "port"),
                # MODIFICATION: Read 'gpu_ids' as a string instead of 'gpu_id' as an int.
                "gpu_ids": config.get(section, "gpu_ids", fallback="0"),
                "gpu_memory_utilization": config.getfloat(section, "gpu_memory_utilization"),
                # AJOUT: Charger la valeur 'dtype', avec "auto" comme valeur par défaut.
                "dtype": config.get(section, "dtype", fallback="auto"),
                # AJOUT: Charger la valeur 'autostart', avec False comme valeur par défaut.
                "autostart": config.getboolean(section, "autostart", fallback=False)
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
        # MODIFICATION: Le nom de la section est maintenant l'ID stable du serveur.
        section_name = server.id
        config[section_name] = {
            "model": server.model,
            "port": str(server.port),
            # MODIFICATION: Save 'gpu_ids' as a string.
            "gpu_ids": server.gpu_ids,
            "gpu_memory_utilization": str(server.gpu_memory_utilization),
            # AJOUT: Sauvegarder l'état du dtype.
            "dtype": server.dtype,
            # AJOUT: Sauvegarder l'état de l'autostart.
            "autostart": str(server.autostart)
        }
        
    with open(CONFIG_FILE, 'w') as configfile:
        configfile.write("# This file stores the configuration of vLLM servers managed by vLLM.manager.\n")
        configfile.write("# It is automatically generated and will be overwritten.\n\n")
        config.write(configfile)