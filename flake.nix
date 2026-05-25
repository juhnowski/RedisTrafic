{
  description = "Стенд для сбора сырых RDB-дампов Redis";

  inputs = {
    nixpkgs.url = "github:nixos/nixpkgs/nixos-unstable";
  };

  outputs = { self, nixpkgs }:
    let
      system = "x86_64-linux"; # Замените на aarch64-linux / x86_64-darwin, если у вас другая платформа
      pkgs = import nixpkgs { inherit system; };
      
      pythonEnv = pkgs.python3.withPackages (ps: [
        ps.redis # Официальный клиент для Redis
      ]);
    in
    {
      devShells.${system}.default = pkgs.mkShell {
        buildInputs = [
          pkgs.cargo
          pkgs.rustc
          pkgs.redis
          pythonEnv
        ];

        shellHook = ''
          export REDIS_DIR="$PWD/redis_data"
          export REDIS_CONF="$REDIS_DIR/redis.conf"
          export PORT=6379
          
          mkdir -p "$REDIS_DIR"

          # Генерируем конфигурацию Redis, отключающую встроенное сжатие RDB
          if [ ! -f "$REDIS_CONF" ]; then
            echo "[Nix] Создание локальной конфигурации Redis..."
            cat <<EOF > "$REDIS_CONF"
port $PORT
dir $REDIS_DIR
dbfilename dump.rdb
# КРИТИЧНО ДЛЯ ТЕСТА: Отключаем встроенное LZF-сжатие строк внутри RDB файла
rdbcompression no
# Отключаем контрольные суммы, чтобы одинаковые данные давали одинаковые байты
rdbchecksum no
# Отключаем фоновое сохранение по таймеру, управлять дампом будем вручную
save ""
EOF
          fi

          echo "--------------------------------------------------------"
          echo " Доступные команды Redis-стенда:"
          echo "   start-redis - Запустить локальный сервер Redis"
          echo "   stop-redis  - Остановить сервер Redis"
          echo "   run-bench   - Сгенерировать данные и забрать RDB-дамп"
          echo "   run-entropy - Вычислить энтропию"
          echo "--------------------------------------------------------"

          alias start-redis="redis-server \$REDIS_CONF --daemonize yes"
          alias stop-redis="redis-cli -p \$PORT shutdown"
          alias run-bench="python collect_redis_blocks.py"
          alias run-entropy="cargo run --release --manifest-path=$PWD/entropy_analyzer/Cargo.toml --"
        '';
      };
    };
}
