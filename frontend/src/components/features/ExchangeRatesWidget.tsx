import { useQuery } from '@tanstack/react-query';
import { exchangeRatesApi } from '@/api';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { ArrowRightLeft } from 'lucide-react';
import { format } from 'date-fns';

export function ExchangeRatesWidget() {
  const { data: rates, isLoading } = useQuery({
    queryKey: ['exchange-rates'],
    queryFn: () => exchangeRatesApi.list(),
    select: (res) => res.data.data,
  });

  if (isLoading || !rates?.length) return null;

  return (
    <Card className="border-border/50">
      <CardHeader className="pb-3">
        <CardTitle className="text-sm font-medium text-muted-foreground flex items-center gap-2">
          <ArrowRightLeft className="h-4 w-4" /> Exchange Rates
        </CardTitle>
        <CardDescription className="text-xs">
          Used for foreign currency expenses
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-2">
        {rates.map((rate) => (
          <div key={rate.id} className="flex items-center justify-between text-sm py-1 border-b border-border/50 last:border-0">
            <div className="flex items-center gap-2 font-medium">
              <span>{rate.from_currency}</span>
              <ArrowRightLeft className="h-3 w-3 text-muted-foreground" />
              <span>{rate.to_currency}</span>
            </div>
            <div className="text-right">
              <span className="font-bold">{rate.rate}</span>
              <div className="text-[10px] text-muted-foreground">
                As of {format(new Date(rate.effective_date), 'MMM d, yyyy')}
              </div>
            </div>
          </div>
        ))}
      </CardContent>
    </Card>
  );
}
