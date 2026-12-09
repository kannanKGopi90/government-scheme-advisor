import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { profileApi } from "@/api/profile.api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

export function ProfilePage() {
  const queryClient = useQueryClient();
  const { data: profile, isLoading } = useQuery({
    queryKey: ["profile"],
    queryFn: profileApi.get,
  });

  const [form, setForm] = useState({
    name: "",
    age: "",
    gender: "",
    occupation: "",
    state: "",
    annual_income: "",
    category: "",
  });

  useEffect(() => {
    if (profile) {
      setForm({
        name: profile.name ?? "",
        age: profile.age !== null ? String(profile.age) : "",
        gender: profile.gender ?? "",
        occupation: profile.occupation ?? "",
        state: profile.state ?? "",
        annual_income: profile.annual_income !== null ? String(profile.annual_income) : "",
        category: profile.category ?? "",
      });
    }
  }, [profile]);

  const mutation = useMutation({
    mutationFn: () =>
      profileApi.update({
        name: form.name || undefined,
        age: form.age ? Number(form.age) : null,
        gender: form.gender || null,
        occupation: form.occupation || null,
        state: form.state || null,
        annual_income: form.annual_income ? Number(form.annual_income) : null,
        category: form.category || null,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["profile"] });
    },
  });

  if (isLoading) {
    return <p className="text-sm text-muted-foreground">Loading profile...</p>;
  }

  return (
    <Card className="mx-auto max-w-2xl">
      <CardHeader>
        <CardTitle>Citizen Eligibility Profile</CardTitle>
      </CardHeader>
      <CardContent>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            mutation.mutate();
          }}
          className="grid gap-4 sm:grid-cols-2"
        >
          <div className="space-y-1 sm:col-span-2">
            <label className="text-sm font-medium">Full Name</label>
            <Input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          </div>
          <div className="space-y-1">
            <label className="text-sm font-medium">Age</label>
            <Input
              type="number"
              value={form.age}
              onChange={(e) => setForm({ ...form, age: e.target.value })}
            />
          </div>
          <div className="space-y-1">
            <label className="text-sm font-medium">Gender</label>
            <Input
              placeholder="Male / Female / Other"
              value={form.gender}
              onChange={(e) => setForm({ ...form, gender: e.target.value })}
            />
          </div>
          <div className="space-y-1">
            <label className="text-sm font-medium">Occupation</label>
            <Input
              placeholder="Farmer / Student / MSME"
              value={form.occupation}
              onChange={(e) => setForm({ ...form, occupation: e.target.value })}
            />
          </div>
          <div className="space-y-1">
            <label className="text-sm font-medium">State</label>
            <Input
              placeholder="e.g. Maharashtra"
              value={form.state}
              onChange={(e) => setForm({ ...form, state: e.target.value })}
            />
          </div>
          <div className="space-y-1">
            <label className="text-sm font-medium">Annual Income (INR)</label>
            <Input
              type="number"
              value={form.annual_income}
              onChange={(e) => setForm({ ...form, annual_income: e.target.value })}
            />
          </div>
          <div className="space-y-1">
            <label className="text-sm font-medium">Category</label>
            <Input
              placeholder="General / OBC / SC / ST / EWS"
              value={form.category}
              onChange={(e) => setForm({ ...form, category: e.target.value })}
            />
          </div>
          <div className="sm:col-span-2">
            <Button type="submit" disabled={mutation.isPending}>
              {mutation.isPending ? "Saving..." : "Save Eligibility Profile"}
            </Button>
            {mutation.isSuccess && (
              <span className="ml-3 text-sm text-green-600">Profile saved.</span>
            )}
          </div>
        </form>
      </CardContent>
    </Card>
  );
}
