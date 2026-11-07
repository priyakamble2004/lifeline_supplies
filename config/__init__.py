# PyMySQL is a pure-Python MySQL driver, so it installs on any host without extra system packages.
try:
    import pymysql
    pymysql.install_as_MySQLdb()
except ImportError:
    pass
