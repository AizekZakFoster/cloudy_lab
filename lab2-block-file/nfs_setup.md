# Часть B лабораторной 2 (NFS) — выполняется на двух виртуальных машинах в одной подсети

В среде, где готовились материалы (песочница без модулей ядра NFS и device-mapper), эти шаги выполнить нельзя.
Команды проверены по документации Ubuntu; запустите их на своих ВМ и приложите вывод.

Сервер (ВМ1, 10.0.0.10):
    sudo apt install -y nfs-kernel-server
    sudo mkdir -p /srv/share && sudo chown nobody:nogroup /srv/share
    echo '/srv/share 10.0.0.0/24(rw,sync,no_subtree_check)' | sudo tee -a /etc/exports
    sudo exportfs -ra && sudo exportfs -v

Клиент (ВМ2):
    sudo apt install -y nfs-common
    sudo mkdir -p /mnt/share && sudo mount -t nfs 10.0.0.10:/srv/share /mnt/share
    echo "10.0.0.10:/srv/share /mnt/share nfs defaults,_netdev 0 0" | sudo tee -a /etc/fstab

Проверка общего доступа: файл, созданный на ВМ2, виден на ВМ1.
Сравнение времени записи (локальный диск и NFS):
    time dd if=/dev/zero of=/data/f bs=1M count=500 oflag=direct
    time dd if=/dev/zero of=/mnt/share/f bs=1M count=500 oflag=direct
Порт 2049 открывайте только для своей подсети, не для 0.0.0.0/0.
LVM (повышенное задание): pvcreate /dev/vdb /dev/vdc; vgcreate vg /dev/vdb /dev/vdc; lvcreate -n data -l 100%FREE vg; mkfs.ext4 /dev/vg/data.
