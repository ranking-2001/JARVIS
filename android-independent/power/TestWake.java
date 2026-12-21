package es.azulones.jarvismobile;
public class TestWake {
    public static void main(String[] args) throws Exception {
        String mac="02:10:20:30:40:50";
        byte[] p=Wake.packet(mac);
        assert p.length==102;
        for(int i=0;i<6;i++) assert p[i]==-1;
        for(int i=6;i<102;i++) assert p[i]==new int[]{2,16,32,48,64,80}[(i-6)%6];
        assert Wake.broadcast(Wake.host("192.168.10.13"),23).getHostAddress().equals("192.168.11.255");
        assert Wake.host("100.64.0.5")!=null;
        for(String bad:new String[]{"00:00:00:00:00:00","FF:FF:FF:FF:FF:FF","bad","012233445566"}){
            try {Wake.packet(bad);throw new AssertionError();}catch(IllegalArgumentException expected){}
        }
        try {Wake.host("8.8.8.8");throw new AssertionError();}catch(IllegalArgumentException expected){}
        String key="e".repeat(64);
        assert Wake.exchangeWith(java.net.InetAddress.getByName(args[0]),39450,key,mac,false);
        assert Wake.exchangeWith(java.net.InetAddress.getByName(args[0]),39451,key,mac,true);
        System.out.println("OK packet/address/status/relay");
    }
}
