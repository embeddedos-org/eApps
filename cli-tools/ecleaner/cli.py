"""Disk cleanup & optimizer — EoS CLI Tool"""
from importlib.metadata import PackageNotFoundError, version

import click


def package_version():
    """Version of the installed package; pyproject.toml is the only place it is written."""
    try:
        return version("eos-ecleaner")
    except PackageNotFoundError:
        return "unknown (not installed)"


@click.group()
@click.version_option(version=package_version())
def main():
    """Disk cleanup & optimizer — EoS CLI Tool"""
    pass

@main.command()
def status():
    """Show current status"""
    click.echo(f"Disk cleanup & optimizer — EoS CLI Tool v{package_version()}")

if __name__ == "__main__":
    main()
